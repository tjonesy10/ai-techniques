//! Local budget admission; no external dispatch or durability semantics.
use std::io::{self, BufRead, Write};

#[derive(Debug)]
struct Ledger {
    cap: u64,
    total: u64,
    receipts: Vec<(u64, u64)>,
}

impl Ledger {
    fn new(cap: u64) -> Self {
        Self { cap, total: 0, receipts: Vec::new() }
    }
    fn charge(&mut self, id: u64, amount: u64) -> bool {
        if let Some((_, previous)) = self.receipts.iter().find(|(i, _)| *i == id) {
            return *previous == amount;
        }
        let Some(total) = self.total.checked_add(amount) else { return false };
        if total > self.cap {
            return false;
        }
        self.receipts.push((id, amount));
        self.total = total;
        true
    }
    fn receipt_text(&self) -> String {
        self.receipts.iter().rev().map(|(i,a)| format!("{i}:{a}")).collect::<Vec<_>>().join(",")
    }
}
fn number(s: &str) -> Result<u64, String> {
    if s.is_empty() || !s.bytes().all(|b| b.is_ascii_digit()) {
        return Err("invalid integer".into())
    }
    s.parse().map_err(|_| "integer out of range".into())
}
fn run() -> Result<(), String> {
    let stdin = io::stdin();
    let mut out = io::BufWriter::new(io::stdout().lock());
    for line in stdin.lock().lines() {
        let line = line.map_err(|e| e.to_string())?;
        let (cap, events) = line.split_once('|').ok_or("missing separator")?;
        let cap = number(cap)?;
        let parsed = events.split(',').map(|p| {
            let (id, amount) = p.split_once(':').ok_or("missing event separator")?;
            Ok::<_, String>((number(id)?, number(amount)?))
        }).collect::<Result<Vec<_>,_>>()?;
        let key = parsed.iter().map(|(i,a)| format!("{i}:{a}")).collect::<Vec<_>>().join(",");
        let mut ledger = Ledger::new(cap);
        for (step, (id, amount)) in parsed.into_iter().enumerate() {
            let ok = ledger.charge(id, amount);
            writeln!(out, "{cap}|{key}|{step}|{ok}|{}|{}", ledger.total,ledger.receipt_text()).map_err(|e| e.to_string())?;
        }
    }
    out.flush().map_err(|e| e.to_string())
}
fn main() {
    if let Err(e) = run() {
        eprintln!("{e}");
        std::process::exit(2);
    }
}
