import { invoke, isTauri } from "@tauri-apps/api/core";
export type Connection = { url: string; token: string };
let connection: Connection | null = null;
export const native = isTauri();
export async function connect(value?: Connection) {
  connection = value || (await invoke<Connection>("connection"));
  const url = new URL(connection.url);
  if (url.protocol !== "http:" || url.hostname !== "127.0.0.1")
    throw Error("Use o endereço local 127.0.0.1 do backend.");
  await api("/health");
}
export async function api<T = any>(
  path: string,
  method = "GET",
  body?: unknown,
): Promise<T> {
  if (!connection) throw Error("Conecte ao serviço local.");
  let response: Response;
  try {
    response = await fetch(connection.url + path, {
      method,
      headers: {
        Authorization: `Bearer ${connection.token}`,
        "Content-Type": "application/json",
      },
      ...(body === undefined ? {} : { body: JSON.stringify(body) }),
    });
  } catch {
    throw Error(
      "O serviço local não respondeu. Reinicie o backend e reconecte; suas respostas confirmadas continuam salvas.",
    );
  }
  if (!response.ok) {
    const data = await response.json().catch(() => ({}));
    throw Error(data.detail || "Não foi possível concluir a operação.");
  }
  if (path === "/backup") {
    const url = URL.createObjectURL(await response.blob());
    const a = document.createElement("a");
    a.href = url;
    a.download = "obsia-backup.sqlite3";
    a.click();
    setTimeout(() => URL.revokeObjectURL(url), 1000);
    return {} as T;
  }
  return response.json();
}
