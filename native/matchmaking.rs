//! A player's next game may start at the previous game's end.
use std::collections::HashMap;
#[repr(C)]
pub struct Slot { person: i64, start: i64, finish: i64 }

/// # Safety
/// Input buffers contain count and size valid Slots. The caller provides
/// count writable output bytes. All buffers are aligned and disjoint.
#[no_mangle]
pub unsafe extern "C" fn conflicts(games: *const Slot, count: usize, busy: *const Slot, size: usize, out: *mut u8) {
    let games=std::slice::from_raw_parts(games,count);
    let busy=std::slice::from_raw_parts(busy,size);
    let out=std::slice::from_raw_parts_mut(out,count);
    let mut calendar:HashMap<i64,Vec<(i64,i64)>>=HashMap::new();
    for s in busy { calendar.entry(s.person).or_default().push((s.start,s.finish)); }
    for slots in calendar.values_mut(){
        slots.sort_unstable();
        let mut last=i64::MIN;
        for (_,end) in slots { last=last.max(*end); *end=last; }
    }
    for (game,flag) in games.iter().zip(out) {
        *flag=calendar.get(&game.person).is_some_and(|slots|{
            let i=slots.partition_point(|&(start,_)| start<game.finish);
            i>0 && slots[i-1].1>game.start
        }) as u8;
    }
}
