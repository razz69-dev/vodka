#![allow(dead_code)]
//! Opt-in CPU attribution for deferred list translation. No global recorder
//! locks, storage allocations or event output inside a timed command. Each
//! thread owns one set of exclusive counters, reset at every chunk.
use std::cell::Cell;
use std::time::Instant;
use windows_sys::Win32::System::Threading::{
    GetCurrentProcessorNumber, GetCurrentThread, GetCurrentThreadId, GetThreadTimes,
};

#[derive(Clone, Copy)]
#[repr(usize)]
pub(crate) enum Stage {
    Other, Lock, Descriptor, Texture, Detile, Upload, Residency, Pipeline, Driver, Dependency,
}
const N: usize = Stage::Dependency as usize + 1;

#[derive(Clone, Copy, Default, Debug)]
pub(crate) struct Sample {
    ns: [u64; N],
    pub(crate) slow_op: u64,
    pub(crate) slow_us: u64,
    pub(crate) tid: u32,
    pub(crate) core: [u32; 2],
    pub(crate) cycles: Option<u64>,
    pub(crate) cpu_us: Option<u64>,
    pub(crate) start_us: u64,
    pub(crate) end_us: u64,
}

impl Sample {
    pub(crate) fn stages_us(self) -> [u64; N] {
        self.ns.map(|ns| ns / 1000)
    }
}

thread_local! {
    static CURRENT: Cell<Option<(Stage, Instant)>> = const { Cell::new(None) };
    static TIMES: Cell<Sample> = const { Cell::new(Sample {
        ns: [0; N], slow_op: 0, slow_us: 0, tid: 0, core: [0; 2],
        cycles: None, cpu_us: None, start_us: 0, end_us: 0,
    }) };
}

pub(crate) fn stamp(now: Instant) -> u64 {
    static ZERO: std::sync::OnceLock<Instant> = std::sync::OnceLock::new();
    now.saturating_duration_since(*ZERO.get_or_init(|| now)).as_micros() as u64
}

fn cycles() -> Option<u64> {
    use windows_sys::Win32::System::WindowsProgramming::QueryThreadCycleTime;
    let mut value = 0;
    // SAFETY: query the calling thread using a valid output pointer.
    (unsafe { QueryThreadCycleTime(GetCurrentThread(), &mut value) } != 0).then_some(value)
}

fn cpu_time() -> Option<u64> {
    use windows_sys::Win32::Foundation::FILETIME;
    let zero = FILETIME { dwLowDateTime: 0, dwHighDateTime: 0 };
    let (mut start, mut end, mut kernel, mut user) = (zero, zero, zero, zero);
    // SAFETY: pseudo-handle to this thread, four independent output values.
    if unsafe { GetThreadTimes(GetCurrentThread(), &mut start, &mut end, &mut kernel, &mut user) } == 0 {
        return None;
    }
    let ticks = |t: FILETIME| (u64::from(t.dwHighDateTime) << 32) | u64::from(t.dwLowDateTime);
    Some((ticks(kernel) + ticks(user)) / 10)
}

#[inline]
fn switch(next: Option<Stage>, now: Instant) -> Option<Stage> {
    let (was, since) = CURRENT.replace(next.map(|s| (s, now)))?;
    TIMES.with(|t| {
        let mut v = t.get();
        v.ns[was as usize] += now.saturating_duration_since(since).as_nanos() as u64;
        t.set(v);
    });
    Some(was)
}

pub(crate) struct Scope(Option<Stage>);
impl Drop for Scope {
    #[inline]
    fn drop(&mut self) {
        if let Some(previous) = self.0 {
            switch(Some(previous), Instant::now());
        }
    }
}

#[inline]
pub(crate) fn stage(s: Stage) -> Scope {
    Scope(if CURRENT.get().is_some() { switch(Some(s), Instant::now()) } else { None })
}

pub(crate) struct Op(u64, Option<Instant>);
#[inline]
pub(crate) fn op(code: u64) -> Op {
    Op(code, CURRENT.get().map(|_| Instant::now()))
}
impl Drop for Op {
    #[inline]
    fn drop(&mut self) {
        if let Some(start) = self.1 {
            let elapsed = start.elapsed().as_micros() as u64;
            TIMES.with(|t| {
                let mut v = t.get();
                if elapsed > v.slow_us {
                    v.slow_us = elapsed;
                    v.slow_op = self.0;
                    t.set(v);
                }
            });
        }
    }
}

// A nested inline translation is charged to the enclosing command. Leave
// its recorder untouched, even during unwinding.
pub(crate) struct Chunk;
impl Chunk {
    pub(crate) fn begin() -> Option<Self> {
        if CURRENT.get().is_some() { return None; }
        let now = Instant::now();
        // SAFETY: both calls are value-only queries for this thread.
        let (tid, core) = unsafe { (GetCurrentThreadId(), GetCurrentProcessorNumber()) };
        TIMES.set(Sample {
            tid, core: [core, core], start_us: stamp(now), cycles: cycles(), cpu_us: cpu_time(), ..Sample::default()
        });
        CURRENT.set(Some((Stage::Other, now)));
        Some(Self)
    }
    pub(crate) fn finish(self) -> Sample {
        let now = Instant::now();
        switch(None, now);
        let mut v = TIMES.get();
        v.end_us = stamp(now);
        // SAFETY: value-only query. Two endpoints cannot establish full scheduling history.
        v.core[1] = unsafe { GetCurrentProcessorNumber() };
        v.cycles = v.cycles.zip(cycles()).map(|(a,b)| b.saturating_sub(a));
        v.cpu_us = v.cpu_us.zip(cpu_time()).map(|(a,b)| b.saturating_sub(a));
        v
    }
}
impl Drop for Chunk {
    fn drop(&mut self) { CURRENT.set(None); }
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn nested_work_is_exclusive_and_a_new_chunk_starts_empty() {
        use std::time::Duration;
        let chunk = Chunk::begin().unwrap();
        assert!(Chunk::begin().is_none());
        let now = Instant::now();
        switch(Some(Stage::Texture), now);
        switch(Some(Stage::Lock), now + Duration::from_micros(7));
        switch(Some(Stage::Texture), now + Duration::from_micros(18));
        switch(None, now + Duration::from_micros(22));
        let t = chunk.finish().stages_us();
        assert_eq!((t[Stage::Texture as usize], t[Stage::Lock as usize]), (11, 11));
        let fresh = Chunk::begin().unwrap();
        assert_eq!(TIMES.get().ns, [0; N]);
        drop(fresh);
        assert!(CURRENT.get().is_none());
    }
}
