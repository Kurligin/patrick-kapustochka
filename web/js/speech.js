/* Единственный голос на странице. Новый запуск всегда обрывает прежний, поэтому старая речь
   доиграть не может: у каждого запуска свой номер run. */
import { bytes } from "./api.js";
import { lineDuration } from "./timeline.js";

const KEEP = 10; // столько разобранных файлов держим в памяти
const clips = new Map();
let context;
let analyser;
let samples;
let run = 0;
let node;
let timer;
let now = null; // {index, offset, startedAt, length}

/* Браузер разрешает звук только внутри нажатия. */
export function unlock() {
  if (!context) {
    context = new AudioContext();
    analyser = context.createAnalyser();
    analyser.fftSize = 512;
    samples = new Float32Array(analyser.fftSize);
    analyser.connect(context.destination);
  }
  if (context.state !== "running") context.resume();
}
export const unlocked = () => Boolean(context);

function clip(url) {
  const found = clips.get(url) ?? bytes(url).then((data) => context.decodeAudioData(data));
  clips.delete(url); // последний использованный — в конец очереди
  clips.set(url, found);
  found.catch(() => clips.delete(url));
  if (clips.size > KEEP) clips.delete(clips.keys().next().value);
  return found;
}
export function preload(lines) {
  if (context) lines.forEach((line) => line.audio_url && clip(line.audio_url).catch(() => {}));
}

export function position() {
  if (!now) return null;
  const passed = now.startedAt == null ? 0 : context.currentTime - now.startedAt;
  return { index: now.index, offset: Math.min(now.length, now.offset + passed) };
}
export const speaking = () => now !== null;

export function stop() {
  run++;
  clearTimeout(timer);
  if (node) {
    node.onended = null;
    node.stop();
    node.disconnect();
    node = null;
  }
  now = null;
}

export function play(lines, { index = 0, offset = 0, onLine, onEnd, onError } = {}) {
  stop();
  unlock();
  const my = run;
  const start = async (i, from) => {
    if (i >= lines.length) {
      stop();
      onEnd?.();
      return;
    }
    const line = lines[i];
    now = { index: i, offset: from, startedAt: null, length: lineDuration(line) };
    onLine?.(i);
    preload(lines.slice(i + 1, i + 3));
    let buffer = null;
    if (line.audio_url) {
      try {
        buffer = await clip(line.audio_url);
      } catch (error) {
        if (my !== run) return;
        stop();
        onError?.(error);
        return;
      }
      if (my !== run) return;
    }
    const next = () => my === run && start(i + 1, 0);
    if (buffer) {
      node = context.createBufferSource();
      node.buffer = buffer;
      node.connect(analyser);
      node.onended = next;
      node.start(0, from);
      now.length = buffer.duration;
    } else timer = setTimeout(next, Math.max(0, now.length - from) * 1000);
    now.startedAt = context.currentTime;
  };
  start(index, offset);
}

/* Громкость сейчас, 0–1: от неё открывается рот. */
export function level() {
  if (!node) return 0;
  analyser.getFloatTimeDomainData(samples);
  let sum = 0;
  for (const value of samples) sum += value * value;
  return Math.min(1, Math.sqrt(sum / samples.length) * 6);
}
