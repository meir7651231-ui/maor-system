/**
 * לפי המדריך שקיבלנו מהלקוח: כשהצד השני דוחה או מנתק, ימות משמיעה צליל-תפוס ומסיימת את השיחה
 * רק אחרי כדקה. כאן מזהים את הצליל (כ-400 הרץ, חצי שנייה צליל וחצי שנייה שקט) ומודיעים מיד.
 * צליל-חיוג רגיל (שנייה צליל, שלוש שקט), דיבור ורעש לא מפעילים את הזיהוי.
 */
type Kind = 'silence' | 'tone' | 'other';

/** מונה מקטעי צליל/שקט רצופים באורך של צליל-תפוס. טהור — מקבל דגימות, מחזיר true כשזוהה. */
export function busyDetector(needed: () => number) {
  let kind: Kind = 'silence', since = 0, last = 0, odd = 0, runs: number[] = [];
  return (k: Kind, now: number): boolean => {
    if (now - last > 200) runs = []; // הדפדפן האט את הטיימר — המדידה לא אמינה
    last = now;
    if (k === 'other') {
      if (++odd > 3) { runs = []; kind = 'other'; since = now; }
      return false;
    }
    odd = 0;
    if (k === kind) return false;
    const len = now - since, was = kind;
    kind = k;
    since = now;
    if (was === 'other' || len < 170 || len > 650) { runs = []; return false; }
    runs = [...runs, len].slice(-11);
    if (runs.length < Math.min(needed(), 11)) return false;
    if (Math.max(...runs) - Math.min(...runs) > 260) { runs = []; return false; }
    return true;
  };
}

/** מאזין לקול שמגיע מהשיחה; מחזיר פונקציית-עצירה. */
export function watchBusyTone(ctx: AudioContext, stream: MediaStream, opts: { needed: () => number; onBusy: () => void }): () => void {
  const analyser = ctx.createAnalyser();
  analyser.fftSize = 2048;
  analyser.smoothingTimeConstant = 0;
  const source = ctx.createMediaStreamSource(stream);
  source.connect(analyser);
  const bins = new Float32Array(analyser.frequencyBinCount);
  const hz = ctx.sampleRate / analyser.fftSize;
  const detect = busyDetector(opts.needed);
  const stop = () => {
    clearInterval(timer);
    try { source.disconnect(); } catch { /* כבר נותק */ }
  };
  const timer = setInterval(() => {
    let all = 0, tone = 0;
    analyser.getFloatFrequencyData(bins);
    for (let i = 4; i * hz < 3500 && i < bins.length; i++) {
      const p = 10 ** (bins[i]! / 10);
      all += p;
      if (i * hz > 340 && i * hz < 520) tone += p;
    }
    if (detect(all < 3e-5 ? 'silence' : tone / all > 0.85 ? 'tone' : 'other', performance.now())) {
      stop();
      opts.onBusy();
    }
  }, 40);
  return stop;
}
