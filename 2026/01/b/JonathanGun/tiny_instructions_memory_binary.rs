// build: --edition 2024 -C opt-level=z -C panic=abort -C lto -C codegen-units=1 -C strip=symbols
use std::io::{Read, Write};

fn main() {
    let mut input = Vec::new();
    let _ = std::io::stdin().read_to_end(&mut input);
    let mut cnt = [0u16; 1000]; // IDs are below 1000, and a count can pass 255
    let mut n = 0;
    for &c in input.iter().chain(b"\n") {
        if c.is_ascii_digit() {
            n = n * 10 + (c - b'0') as usize;
        } else if n > 0 {
            cnt[n] += 1;
            n = 0;
        }
    }
    let mut best = [0usize; 3];
    for v in 1..cnt.len() {
        if cnt[v] == 0 {
            continue;
        }
        if let Some(i) = (0..3).find(|&i| cnt[best[i]] == 0 || cnt[v] < cnt[best[i]]) {
            best.copy_within(i..2, i + 1);
            best[i] = v;
        }
    }
    let mut p = (best[0] * best[1] * best[2]) as u64;
    let mut out = [b'\n'; 21];
    let mut s = 20;
    loop {
        s -= 1;
        out[s] = b'0' + (p % 10) as u8;
        p /= 10;
        if p == 0 {
            break;
        }
    }
    let _ = std::io::stdout().write_all(&out[s..]);
}
