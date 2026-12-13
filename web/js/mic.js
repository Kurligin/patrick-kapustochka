/* Запись голоса: браузерный формат -> WAV 16 кГц моно -> /api/stt. Одна запись на страницу. */
import { api } from "./api.js";

const MAX_SECONDS = 24; // сервер принимает до 25
const TROUBLES = {
  NotAllowedError: "Микрофон запрещён в браузере. Разрешите доступ или напишите текстом",
  NotFoundError: "Микрофон не найден. Напишите текстом",
};
let turn = 0;
let recording = null;

/* state: idle, wait, rec, stt; owner — чья это кнопка */
export const mic = { state: "idle", owner: null };

function encodeWav(samples) {
  const view = new DataView(new ArrayBuffer(44 + samples.length * 2));
  const text = (at, value) => [...value].forEach((c, i) => view.setUint8(at + i, c.charCodeAt(0)));
  text(0, "RIFF");
  view.setUint32(4, 36 + samples.length * 2, true);
  text(8, "WAVEfmt ");
  view.setUint32(16, 16, true);
  view.setUint16(20, 1, true);
  view.setUint16(22, 1, true);
  view.setUint32(24, 16000, true);
  view.setUint32(28, 32000, true);
  view.setUint16(32, 2, true);
  view.setUint16(34, 16, true);
  text(36, "data");
  view.setUint32(40, samples.length * 2, true);
  samples.forEach((s, i) => view.setInt16(44 + i * 2, Math.max(-1, Math.min(1, s)) * 32767, true));
  return view.buffer;
}

async function toWav(blob) {
  const audio = await new OfflineAudioContext(1, 1, 16000).decodeAudioData(await blob.arrayBuffer());
  return encodeWav(audio.getChannelData(0));
}

export function cancelMic() {
  turn++;
  clearTimeout(recording?.timer);
  recording?.stream.getTracks().forEach((track) => track.stop());
  recording = null;
  mic.state = "idle";
  mic.owner = null;
}

/* handlers: onText(text), onError(message), onChange() */
export async function startMic(owner, handlers) {
  cancelMic();
  const my = turn;
  mic.state = "wait";
  mic.owner = owner;
  handlers.onChange();
  try {
    if (!navigator.mediaDevices) throw new DOMException("", "NotFoundError");
    const stream = await navigator.mediaDevices.getUserMedia({ audio: { channelCount: 1 } });
    if (my !== turn) {
      stream.getTracks().forEach((track) => track.stop());
      return;
    }
    const recorder = new MediaRecorder(stream);
    const chunks = [];
    recorder.ondataavailable = (event) => chunks.push(event.data);
    recorder.start();
    recording = { stream, recorder, chunks, handlers, timer: setTimeout(stopMic, MAX_SECONDS * 1000) };
    mic.state = "rec";
    handlers.onChange();
  } catch (error) {
    if (my !== turn) return;
    cancelMic();
    handlers.onError(TROUBLES[error.name] ?? "Не получилось включить микрофон. Напишите текстом");
  }
}

export async function stopMic() {
  if (mic.state !== "rec") {
    if (mic.state === "wait") cancelMic();
    return;
  }
  const { stream, recorder, chunks, handlers, timer } = recording;
  const my = turn;
  clearTimeout(timer);
  mic.state = "stt";
  handlers.onChange();
  try {
    await new Promise((done) => {
      recorder.onstop = done;
      recorder.stop();
    });
    stream.getTracks().forEach((track) => track.stop());
    const body = await toWav(new Blob(chunks, { type: recorder.mimeType }));
    if (my !== turn) return;
    const { text } = await api("stt", { method: "POST", body });
    if (my !== turn) return;
    cancelMic();
    if (text) handlers.onText(text);
    else handlers.onError("Речь не распознана. Повторите или напишите текстом");
  } catch (error) {
    if (my !== turn) return;
    cancelMic();
    handlers.onError(error.status === undefined ? "Запись слишком короткая" : error.message);
  }
}
