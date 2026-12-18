//! Minimal WAD reader for classic Doom map lumps (VERTEXES, THINGS).
//! Layouts follow the public data specifications used by id Doom / Chocolate Doom;
//! this crate does **not** embed GPL engine source.

use std::fs::File;
use std::io::{Read, Seek, SeekFrom};
use std::path::Path;

use thiserror::Error;

#[derive(Debug, Error)]
pub enum WadError {
    #[error("io: {0}")]
    Io(#[from] std::io::Error),
    #[error("invalid WAD header")]
    BadHeader,
    #[error("map {0} not found")]
    MapNotFound(String),
    #[error("missing {0} lump for map {1}")]
    MissingLump(&'static str, String),
}

#[derive(Clone, Debug)]
pub struct WadLump {
    pub offset: u32,
    pub size: u32,
    pub name: String,
}

#[derive(Clone, Debug, Default)]
pub struct MapSummary {
    /// Axis-aligned bounds in Doom world units (same as original engine).
    pub min_x: i16,
    pub max_x: i16,
    pub min_y: i16,
    pub max_y: i16,
    /// Player 1 start (thing type 1), if present.
    pub player1: Option<(i16, i16)>,
}

fn parse_lump_name(raw: &[u8; 8]) -> String {
    let end = raw.iter().position(|&b| b == 0).unwrap_or(8);
    String::from_utf8_lossy(&raw[..end]).trim().to_string()
}

fn is_likely_map_marker(name: &str, size: u32) -> bool {
    if size != 0 {
        return false;
    }
    let b = name.as_bytes();
    // E1M1, MAP01, etc.
    matches!(
        b.len(),
        4..=8 if b.iter().all(|c| c.is_ascii_alphanumeric())
    )
}

/// Load map geometry summary from a classic IWAD/PWAD.
pub fn summarize_map(path: &Path, map_label: &str) -> Result<MapSummary, WadError> {
    let mut f = File::open(path)?;
    let mut hdr = [0u8; 12];
    f.read_exact(&mut hdr)?;
    if &hdr[0..4] != b"IWAD" && &hdr[0..4] != b"PWAD" {
        return Err(WadError::BadHeader);
    }
    let num_lumps = u32::from_le_bytes(hdr[4..8].try_into().unwrap());
    let dir_ofs = u32::from_le_bytes(hdr[8..12].try_into().unwrap()) as u64;

    f.seek(SeekFrom::Start(dir_ofs))?;
    let mut lumps = Vec::<WadLump>::with_capacity(num_lumps as usize);
    for _ in 0..num_lumps {
        let mut e = [0u8; 16];
        f.read_exact(&mut e)?;
        let offset = u32::from_le_bytes(e[0..4].try_into().unwrap());
        let size = u32::from_le_bytes(e[4..8].try_into().unwrap());
        let mut name_raw = [0u8; 8];
        name_raw.copy_from_slice(&e[8..16]);
        lumps.push(WadLump {
            offset,
            size,
            name: parse_lump_name(&name_raw),
        });
    }

    let start = lumps
        .iter()
        .position(|l| l.name.eq_ignore_ascii_case(map_label) && is_likely_map_marker(&l.name, l.size))
        .ok_or_else(|| WadError::MapNotFound(map_label.to_string()))?;

    let mut vertex_lump: Option<&WadLump> = None;
    let mut things_lump: Option<&WadLump> = None;

    for l in lumps.iter().skip(start + 1) {
        if is_likely_map_marker(&l.name, l.size) {
            break;
        }
        if l.name.eq_ignore_ascii_case("VERTEXES") {
            vertex_lump = Some(l);
        }
        if l.name.eq_ignore_ascii_case("THINGS") {
            things_lump = Some(l);
        }
    }

    let vl = vertex_lump.ok_or_else(|| WadError::MissingLump("VERTEXES", map_label.to_string()))?;
    let tl = things_lump.ok_or_else(|| WadError::MissingLump("THINGS", map_label.to_string()))?;

    let mut summary = MapSummary::default();
    read_vertices(&mut f, vl, &mut summary)?;
    read_things_player1(&mut f, tl, &mut summary)?;
    Ok(summary)
}

fn read_vertices(f: &mut File, lump: &WadLump, out: &mut MapSummary) -> Result<(), WadError> {
    f.seek(SeekFrom::Start(lump.offset as u64))?;
    let mut buf = vec![0u8; lump.size as usize];
    f.read_exact(&mut buf)?;
    if buf.len() % 4 != 0 {
        return Ok(());
    }
    let mut first = true;
    for chunk in buf.chunks_exact(4) {
        let x = i16::from_le_bytes(chunk[0..2].try_into().unwrap());
        let y = i16::from_le_bytes(chunk[2..4].try_into().unwrap());
        if first {
            out.min_x = x;
            out.max_x = x;
            out.min_y = y;
            out.max_y = y;
            first = false;
        } else {
            out.min_x = out.min_x.min(x);
            out.max_x = out.max_x.max(x);
            out.min_y = out.min_y.min(y);
            out.max_y = out.max_y.max(y);
        }
    }
    Ok(())
}

fn read_things(f: &mut File, lump: &WadLump) -> Result<Vec<(i16, i16, u16)>, WadError> {
    f.seek(SeekFrom::Start(lump.offset as u64))?;
    let mut buf = vec![0u8; lump.size as usize];
    f.read_exact(&mut buf)?;
    if buf.len() % 10 != 0 {
        return Ok(vec![]);
    }
    let mut v = Vec::new();
    for chunk in buf.chunks_exact(10) {
        let x = i16::from_le_bytes(chunk[0..2].try_into().unwrap());
        let y = i16::from_le_bytes(chunk[2..4].try_into().unwrap());
        let kind = u16::from_le_bytes(chunk[6..8].try_into().unwrap());
        v.push((x, y, kind));
    }
    Ok(v)
}

fn read_things_player1(f: &mut File, lump: &WadLump, out: &mut MapSummary) -> Result<(), WadError> {
    for (x, y, kind) in read_things(f, lump)? {
        if kind == 1 {
            out.player1 = Some((x, y));
            break;
        }
    }
    Ok(())
}

/// Quantize Doom (x, y) into MIDDLE-EARTH grid cells [0, gw-1] x [0, gh-1].
pub fn doom_to_me_cell(
    x: i16,
    y: i16,
    bounds: &MapSummary,
    gw: u32,
    gh: u32,
) -> (i32, i32) {
    let gw = gw.max(1) as i64;
    let gh = gh.max(1) as i64;
    let min_x = bounds.min_x as i64;
    let max_x = bounds.max_x as i64;
    let min_y = bounds.min_y as i64;
    let max_y = bounds.max_y as i64;
    let mut nx = if max_x > min_x {
        (x as i64 - min_x) * (gw - 1) / (max_x - min_x)
    } else {
        0
    };
    let mut ny = if max_y > min_y {
        (y as i64 - min_y) * (gh - 1) / (max_y - min_y)
    } else {
        0
    };
    nx = nx.clamp(0, gw - 1);
    ny = ny.clamp(0, gh - 1);
    (nx as i32, ny as i32)
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn quantize_centered() {
        let b = MapSummary {
            min_x: 0,
            max_x: 100,
            min_y: 0,
            max_y: 100,
            player1: None,
        };
        // Matches integrations/bridge/me_gzdoom_bridge.py::quantize:
        // int(((50 - 0) / (100 - 0)) * (20 - 1)) == int(9.5) == 9
        let (gx, gy) = doom_to_me_cell(50, 50, &b, 20, 20);
        assert_eq!((gx, gy), (9, 9));
    }

    #[test]
    fn quantize_bounds_and_clamping() {
        let b = MapSummary {
            min_x: -100,
            max_x: 100,
            min_y: 0,
            max_y: 200,
            player1: None,
        };
        assert_eq!(doom_to_me_cell(-100, 0, &b, 20, 20), (0, 0));
        assert_eq!(doom_to_me_cell(100, 200, &b, 20, 20), (19, 19));
        assert_eq!(doom_to_me_cell(-500, -50, &b, 20, 20), (0, 0));
        assert_eq!(doom_to_me_cell(500, 500, &b, 20, 20), (19, 19));

        let degenerate = MapSummary {
            min_x: 42,
            max_x: 42,
            min_y: 7,
            max_y: 7,
            player1: None,
        };
        assert_eq!(doom_to_me_cell(42, 7, &degenerate, 20, 20), (0, 0));
    }
}
