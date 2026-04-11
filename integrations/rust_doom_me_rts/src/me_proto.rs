//! JSON line protocol client (matches `docs/protocol-v1.md`).

use serde_json::{json, Value};
use thiserror::Error;
use tokio::io::{AsyncBufReadExt, AsyncWriteExt, BufReader};
use tokio::net::TcpStream;

#[derive(Debug, Error)]
pub enum MeError {
    #[error("io: {0}")]
    Io(#[from] std::io::Error),
    #[error("json: {0}")]
    Json(#[from] serde_json::Error),
    #[error("join failed: {0}")]
    Join(String),
}

/// Writer half after successful `join` / `welcome`.
pub struct MeSession {
    pub session_id: String,
    pub entity_id: String,
    writer: tokio::net::tcp::OwnedWriteHalf,
}

impl MeSession {
    /// Connect, send join, read welcome; returns session writer and reader for inbound lines.
    pub async fn connect(
        host: &str,
        port: u16,
        client_id: &str,
        team: &str,
    ) -> Result<(Self, BufReader<tokio::net::tcp::OwnedReadHalf>), MeError> {
        let addr = format!("{host}:{port}");
        let stream = TcpStream::connect(&addr).await?;
        let (r, w) = stream.into_split();
        let mut reader = BufReader::new(r);
        let mut writer = w;

        let join = json!({
            "type": "join",
            "client_id": client_id,
            "role": "RTS",
            "team": team,
        });
        write_line(&mut writer, &join).await?;

        let mut line = String::new();
        reader.read_line(&mut line).await?;
        let welcome: Value = serde_json::from_str(line.trim())?;
        if welcome["type"] != "welcome" {
            return Err(MeError::Join(line));
        }
        let session_id = welcome["session_id"].as_str().unwrap_or("").to_string();
        let entity_id = welcome["entity_id"].as_str().unwrap_or("").to_string();

        Ok((
            Self {
                session_id,
                entity_id,
                writer,
            },
            reader,
        ))
    }

    pub async fn move_to(&mut self, x: i32, y: i32) -> Result<(), MeError> {
        let msg = json!({
            "type": "action",
            "action_type": "MOVE_TO",
            "payload": {"target": [x, y], "preserve_facing": false},
        });
        write_line(&mut self.writer, &msg).await
    }

    pub async fn ping_map(&mut self, x: i32, y: i32) -> Result<(), MeError> {
        let msg = json!({
            "type": "action",
            "action_type": "PING_MAP",
            "payload": {"point": [x, y]},
        });
        write_line(&mut self.writer, &msg).await
    }
}

pub async fn write_line(
    writer: &mut tokio::net::tcp::OwnedWriteHalf,
    v: &Value,
) -> Result<(), MeError> {
    let mut s = serde_json::to_string(v)?;
    s.push('\n');
    writer.write_all(s.as_bytes()).await?;
    writer.flush().await?;
    Ok(())
}
