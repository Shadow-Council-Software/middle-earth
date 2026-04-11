//! `me-doom-rts` — load a classic Doom map from a WAD, derive a 2D command plane,
//! and drive the MIDDLE-EARTH **RTS** TCP slot (authoritative 20×20 grid).
//!
//! This is a **data-level** integration (WAD lumps), not a full Rust port of the
//! Doom renderer or play-sim. See `README.md` and `../../../docs/DOOM_SOURCE_RUST_RTS.md`.

mod me_proto;
mod wad;

use std::path::PathBuf;

use clap::Parser;
use tokio::io::{AsyncBufReadExt, BufReader};
use tokio::sync::mpsc;

use me_proto::MeSession;
use wad::{doom_to_me_cell, summarize_map, MapSummary};

const ME_GRID_W: u32 = 20;
const ME_GRID_H: u32 = 20;

#[derive(Parser, Debug)]
#[command(name = "me-doom-rts")]
#[command(about = "Doom WAD-aware MIDDLE-EARTH RTS client")]
struct Args {
    /// Path to IWAD or PWAD (Doom 1 / 2 style).
    #[arg(long)]
    wad: PathBuf,
    /// Map lump label (e.g. E1M1, MAP01).
    #[arg(long, default_value = "E1M1")]
    map: String,
    #[arg(long, default_value = "127.0.0.1")]
    host: String,
    #[arg(long, default_value_t = 8765)]
    port: u16,
    #[arg(long)]
    client_id: String,
    /// middle-earth team: alpha | beta
    #[arg(long)]
    team: String,
}

#[derive(Debug)]
enum UiCmd {
    Line(String),
    Quit,
}

fn clamp_doom(x: i16, y: i16, b: &MapSummary) -> (i16, i16) {
    let x = x.clamp(b.min_x, b.max_x);
    let y = y.clamp(b.min_y, b.max_y);
    (x, y)
}

/// Doom: y increases toward north (classic map coordinate system).
fn step_doom(dir: &str, x: i16, y: i16, b: &MapSummary, step: i16) -> (i16, i16) {
    let (mut nx, mut ny) = (x, y);
    match dir {
        "n" => ny += step,
        "s" => ny -= step,
        "e" => nx += step,
        "w" => nx -= step,
        _ => {}
    }
    clamp_doom(nx, ny, b)
}

#[tokio::main]
async fn main() -> Result<(), Box<dyn std::error::Error>> {
    let args = Args::parse();
    let team = args.team.to_lowercase();
    if team != "alpha" && team != "beta" {
        eprintln!("team must be alpha or beta");
        std::process::exit(2);
    }

    let summary = summarize_map(&args.wad, &args.map)?;
    eprintln!(
        "[wad] map={} bounds x=[{},{}] y=[{},{}] player1={:?}",
        args.map, summary.min_x, summary.max_x, summary.min_y, summary.max_y, summary.player1
    );

    let (mut cx, mut cy) = summary
        .player1
        .unwrap_or_else(|| ((summary.min_x + summary.max_x) / 2, (summary.min_y + summary.max_y) / 2));

    let (mut me, mut inbound) = MeSession::connect(&args.host, args.port, &args.client_id, &team).await?;
    eprintln!(
        "[me] joined session_id={} entity_id={}",
        me.session_id, me.entity_id
    );

    tokio::spawn(async move {
        let mut line = String::new();
        loop {
            line.clear();
            match inbound.read_line(&mut line).await {
                Ok(0) | Err(_) => break,
                Ok(_) => {}
            }
            let t = line.trim();
            if let Ok(v) = serde_json::from_str::<serde_json::Value>(t) {
                if v["type"] == "state" {
                    let tick = &v["snapshot"]["tick"];
                    let last = &v["snapshot"]["last_event"];
                    eprintln!("[me <<] tick={tick} last={last}");
                } else if v["type"] != "welcome" {
                    eprintln!("[me <<] {t}");
                }
            }
        }
    });

    let (tx, mut rx) = mpsc::channel::<UiCmd>(32);
    tokio::spawn(async move {
        let stdin = tokio::io::stdin();
        let mut lines = BufReader::new(stdin).lines();
        while let Ok(Some(line)) = lines.next_line().await {
            let t = line.trim();
            if t.eq_ignore_ascii_case("quit") || t.eq_ignore_ascii_case("q") {
                let _ = tx.send(UiCmd::Quit).await;
                break;
            }
            let _ = tx.send(UiCmd::Line(line)).await;
        }
    });

    let mut last_cell: Option<(i32, i32)> = None;
    let step = ((summary.max_x - summary.min_x).unsigned_abs() / 40).max(32) as i16;

    while let Some(cmd) = rx.recv().await {
        match cmd {
            UiCmd::Quit => break,
            UiCmd::Line(s) => {
                let parts: Vec<&str> = s.split_whitespace().collect();
                if parts.is_empty() {
                    continue;
                }
                let head = parts[0].to_lowercase();
                match head.as_str() {
                    "help" | "h" => {
                        eprintln!("n s e w — nudge commander in Doom units (y north+)");
                        eprintln!("go <gx> <gy> — ME grid MOVE_TO");
                        eprintln!("ping <gx> <gy> — ME PING_MAP");
                        eprintln!("where — show doom pos + ME cell");
                        eprintln!("quit");
                    }
                    "where" => {
                        let (gx, gy) = doom_to_me_cell(cx, cy, &summary, ME_GRID_W, ME_GRID_H);
                        eprintln!("[cmd] doom=({cx},{cy}) me_grid=({gx},{gy})");
                    }
                    "n" | "s" | "e" | "w" => {
                        (cx, cy) = step_doom(head.as_str(), cx, cy, &summary, step);
                        let (gx, gy) = doom_to_me_cell(cx, cy, &summary, ME_GRID_W, ME_GRID_H);
                        if last_cell != Some((gx, gy)) {
                            me.move_to(gx, gy).await?;
                            last_cell = Some((gx, gy));
                        }
                        eprintln!("[cmd] doom=({cx},{cy}) -> me=({gx},{gy})");
                    }
                    "go" if parts.len() >= 3 => {
                        let gx: i32 = parts[1].parse()?;
                        let gy: i32 = parts[2].parse()?;
                        me.move_to(gx, gy).await?;
                        last_cell = Some((gx, gy));
                    }
                    "ping" if parts.len() >= 3 => {
                        let gx: i32 = parts[1].parse()?;
                        let gy: i32 = parts[2].parse()?;
                        me.ping_map(gx, gy).await?;
                    }
                    _ => eprintln!("unknown: {s} (try help)"),
                }
            }
        }
    }

    Ok(())
}
