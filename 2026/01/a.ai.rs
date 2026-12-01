use std::io::Read;

fn main() {
    let mut input = Vec::new();
    std::io::stdin().read_to_end(&mut input).unwrap();
    let mut cnt = vec![0u32; 10000];
    let mut n = 0;
    for &c in input.iter().chain(b"\n") {
        if c.is_ascii_digit() {
            n = n * 10 + (c - b'0') as usize;
        } else if n > 0 {
            cnt[n] += 1;
            n = 0;
        }
    }
    let mut seen: Vec<usize> = (1..cnt.len()).filter(|&v| cnt[v] > 0).collect();
    seen.sort_by_key(|&v| std::cmp::Reverse(cnt[v]));
    println!("{}", seen[..3].iter().map(|&v| v as u64).product::<u64>());
}
