use serde::{Deserialize, Serialize};
use std::{io::{BufRead, BufReader}, process::{Child, Command, Stdio}, sync::Mutex, time::Duration};
use tauri::Manager;

#[derive(Clone, Deserialize, Serialize)]
struct Connection { url: String, token: String }
struct Backend { child: Mutex<Option<Child>>, connection: Connection }

#[tauri::command]
fn connection(state: tauri::State<'_, Backend>) -> Connection { state.connection.clone() }

fn start_backend() -> Result<Backend, Box<dyn std::error::Error>> {
    let mut command = if cfg!(debug_assertions) {
        let root = std::path::PathBuf::from(env!("CARGO_MANIFEST_DIR")).parent().unwrap().to_path_buf();
        let mut c = Command::new(root.join(".venv/bin/python"));
        c.arg(root.join("backend/run.py"));
        c
    } else {
        let executable = std::env::current_exe()?.parent().unwrap().join("obsia-backend");
        Command::new(executable)
    };
    let mut child = command.env("OBSIA_PARENT_PIPE", "1")
        .stdin(Stdio::piped()).stdout(Stdio::piped()).stderr(Stdio::null()).spawn()?;
    let stdout = child.stdout.take().ok_or("Backend não forneceu conexão")?;
    let (sender, receiver) = std::sync::mpsc::channel();
    std::thread::spawn(move || {
        let mut reader = BufReader::new(stdout);
        let mut line = String::new();
        let result = reader.read_line(&mut line).map(|_| line);
        let _ = sender.send(result);
    });
    let result = receiver.recv_timeout(Duration::from_secs(30));
    let connection: Connection = match result {
        Ok(Ok(line)) => match serde_json::from_str(&line) {
            Ok(value) => value,
            Err(_) => { let _ = child.kill(); let _ = child.wait(); return Err("Conexão do backend inválida".into()); }
        },
        _ => { let _ = child.kill(); let _ = child.wait(); return Err("O backend local não iniciou em 30 segundos".into()); }
    };
    Ok(Backend { child: Mutex::new(Some(child)), connection })
}

fn main() {
    let app = tauri::Builder::default()
        .plugin(tauri_plugin_dialog::init())
        .setup(|app| { app.manage(start_backend()?); Ok(()) })
        .invoke_handler(tauri::generate_handler![connection])
        .build(tauri::generate_context!())
        .expect("Não foi possível iniciar o ObsIA. Verifique os pré-requisitos e o backend local.");
    app.run(|handle, event| {
        if let tauri::RunEvent::Exit = event {
            let backend = handle.state::<Backend>();
            let process = backend.child.lock().unwrap().take();
            if let Some(mut child) = process {
                // Closing stdin also causes graceful exit if the parent is terminated unexpectedly.
                child.stdin.take();
                std::thread::spawn(move || {
                    for _ in 0..20 {
                        if let Ok(Some(_)) = child.try_wait() { return; }
                        std::thread::sleep(Duration::from_millis(100));
                    }
                    let _ = child.kill(); let _ = child.wait();
                });
            }
        }
    });
}
