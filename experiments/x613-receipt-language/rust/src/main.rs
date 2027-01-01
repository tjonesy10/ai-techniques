mod receipt;
use receipt::*;
fn bit(mask: u64, n: u64) -> bool { mask & (1 << n) != 0 }
fn case(mask: u64, mode: u64) -> Decision {
    let expected = Binding { provider: 10, scope: 20, key: 30, payload: [0; 32] };
    let rev = if bit(mask, 1) { 0 } else { 42 };
    let grant = ReadGrant {
        allowed: !bit(mask, 0),
        revision: rev + u64::from(bit(mask, 2)),
        actor: 90 + u64::from(bit(mask, 3)),
        scope: 20 + u64::from(bit(mask, 4)),
        key: 30 + u64::from(bit(mask, 5)),
    };
    let mut payload = [0; 32];
    payload[31] = u8::from(bit(mask, 10));
    let observed = Receipt {
        binding: Binding {
            provider: 10 + u64::from(bit(mask, 7)),
            scope: 20 + u64::from(bit(mask, 8)),
            key: 30 + u64::from(bit(mask, 9)),
            payload,
        },
        effect: if bit(mask, 11) { 0 } else { 77 },
    };
    let prior = match mode {
        0 => None,
        1 => Some(observed),
        _ => Some(Receipt { effect: observed.effect + 1, ..observed }),
    };
    release(expected, 90, rev, grant, observed, !bit(mask, 6), prior)
}
fn label(d: Decision) -> u8 {
    match d { Decision::HoldRead => 0, Decision::InvalidEvidence => 1, Decision::First => 2, Decision::Replay => 3, Decision::Conflict => 4 }
}
fn main() {
    for mask in 0..4096 {
        for mode in 0..3 {
            println!("{}", label(case(mask, mode)));
        }
    }
}
#[test]
fn complete_matrix() {
    for mask in 0..4096 {
        for mode in 0..3 {
            let gold = if mask % 64 != 0 { 0 } else if mask / 64 != 0 { 1 } else { 2 + mode as u8 };
            assert_eq!(label(case(mask, mode)), gold, "mask {mask} mode {mode}");
        }
    }
}
