/**
 * 📞 מנוע-השיחה בדפדפן (SIP על WebSocket מאובטח + WebRTC, ימות המשיח) — בלי מסך ובלי store.
 * נבנה לפי המדריך שקיבלנו מהלקוח והותאם לאורביט. ‏JsSIP נטען רק כאן, ב-import דינמי.
 *
 * העיקרון: כל עוד החייגן לא מחובר — כל כפתורי 📞 ממשיכים לעבוד בדיוק כמו היום (‎tel:‎).
 */
import { watchBusyTone } from './busyTone';
import { DialerCredentialsError, type DialerCredentials } from './dialerTypes';
import { isIsraeliDial, normalizeDial } from './phoneNumber';

export type PhoneState = 'offline' | 'connecting' | 'ready' | 'calling' | 'ringing' | 'incoming' | 'active';
export interface PhoneView {
  state: PhoneState;
  number: string;
  answeredAt: number;
  muted: boolean;
  /** הודעה לעובד/ת בעברית; '' = אין. */
  message: string;
  /** אפשר להציע "ניסיון חוזר" (החיבור נכשל ולא ינוסה שוב לבד). */
  canRetry: boolean;
  /** המייל של העובד/ת לא אושר — מציעים לשלוח קישור-אישור. */
  needsMail: boolean;
  /** המספר שהצד השני רואה, כפי שהוגדר בימות. */
  callerId: string;
}
export const PHONE_IDLE: PhoneView = { state: 'offline', number: '', answeredAt: 0, muted: false, message: '', canRetry: false, needsMail: false, callerId: '' };

/** מה עושים כשפרטי-החיבור לא הגיעו: שקט (לעובד/ת אין חייגן) · הודעה בלבד · הודעה וניסיון נוסף. טהור. */
export function failurePlan(code: string): 'quiet' | 'tell' | 'retry' {
  if (['off', 'no-ext', 'no-key', 'not-member'].includes(code)) return 'quiet';
  if (['unverified', 'manager-unverified', 'no-account', 'not-browser', 'no-password', 'yemot-refused', 'signed-out', 'bad-org'].includes(code)) return 'tell';
  return 'retry';
}
/** 10ש׳ ⇐ 30ש׳ ⇐ דקה ⇐ 5 דקות. */
export const retryDelay = (attempt: number): number => [10_000, 30_000, 60_000][attempt] ?? 300_000;

/** למה השיחה לא יצאה — בעברית לעובד/ת. טהור. */
export function failReason(p: { incoming: boolean; cause?: string; status?: number }): string {
  const { cause, status: s = 0 } = p;
  if (p.incoming) return 'שיחה שלא נענתה';
  if (cause === 'Canceled') return 'השיחה בוטלה';
  if (s === 486 || s === 600) return 'תפוס';
  if (cause === 'No Answer' || [408, 480, 487].includes(s)) return 'אין מענה';
  if (s === 603) return 'השיחה נדחתה';
  if ([404, 484, 604].includes(s)) return 'המספר לא קיים';
  if (s === 402 || s === 403) return 'ימות המשיח לא אישרה את השיחה. ייתכן שנגמרו היחידות';
  return 'השיחה לא יצאה' + (s ? ' (' + s + ')' : '');
}

const NO_WEBRTC = 'הדפדפן חוסם שיחות קול (WebRTC). צריך לאפשר אותן בהגדרות הדפדפן או הסינון';
const MIC_ERRORS: Record<string, string> = {
  NotAllowedError: 'הדפדפן לא קיבל אישור למיקרופון. מאשרים בסמל שליד כתובת האתר ומנסים שוב',
  NotFoundError: 'לא נמצא מיקרופון במחשב',
  NotReadableError: 'המיקרופון תפוס בתוכנה אחרת',
};

/* הטיפוסים המינימליים שאנחנו צריכים מ-JsSIP (הטיפוסים שלה נשענים על Node). */
type On = (ev: string, cb: (e: SipEvent) => void) => void;
interface SipEvent {
  originator?: string; session?: SipSession; cause?: string; ready?: () => void;
  response?: { status_code?: number }; message?: { status_code?: number }; peerconnection?: RTCPeerConnection;
}
interface SipSession {
  on: On; connection: RTCPeerConnection | null; remote_identity: { uri: { user: string } };
  answer: (o: object) => void; terminate: (o?: object) => void; mute: (o: object) => void; unmute: (o: object) => void;
}
interface SipUa { on: On; start: () => void; stop: () => void; call: (target: string, o: object) => SipSession }
export interface SipLib {
  UA: new (o: object) => SipUa;
  WebSocketInterface: new (url: string) => object;
}
interface Call { incoming: boolean; number: string; answeredAt: number; session: SipSession | null; mic: MediaStream | null; answering: boolean; reason: string; stopRing: () => void; stops: Array<() => void> }

export async function loadSip(): Promise<SipLib> {
  const m = (await import('jssip')) as unknown as SipLib & { default?: SipLib };
  return typeof m.UA === 'function' ? m : m.default!;
}

export class WebPhone {
  private view: PhoneView = PHONE_IDLE;
  private readonly subs = new Set<(v: PhoneView) => void>();
  private ua: SipUa | null = null;
  private call: Call | null = null;
  private registered = false;
  private everRegistered = false;
  private renewed = false;
  private rejoin = false;
  /** ההודעה המוצגת היא על החיבור (ולא סיבת-סיום של שיחה) ⇒ נמחקת כשמתחברים. */
  private note = false;
  private drops = 0;
  private attempt = 0;
  private gen = 0;
  private host = '';
  private timer: ReturnType<typeof setTimeout> | undefined;
  private ctx: AudioContext | null = null;
  private readonly audio = Object.assign(new Audio(), { autoplay: true });
  private readonly deps: { loadSip: () => Promise<SipLib>; credentials: (fresh: boolean) => Promise<DialerCredentials>; onIncoming: (number: string) => void };

  constructor(deps: WebPhone['deps']) { this.deps = deps; }

  get current(): PhoneView { return this.view; }
  subscribe(cb: (v: PhoneView) => void): () => void { this.subs.add(cb); return () => this.subs.delete(cb); }
  private set(patch: Partial<PhoneView>) {
    this.view = { ...this.view, ...patch };
    for (const cb of this.subs) cb(this.view);
  }
  private idleState(): PhoneState { return this.registered ? 'ready' : 'offline'; }

  /* ── חיבור ── */
  async connect(fresh = false): Promise<void> {
    if (this.ua || this.view.state === 'connecting') return;
    clearTimeout(this.timer);
    const gen = ++this.gen;
    this.set({ state: 'connecting', ...(this.view.canRetry ? { message: '', canRetry: false, needsMail: false } : {}) });
    let c: DialerCredentials, sip: SipLib;
    try {
      [c, sip] = await Promise.all([this.deps.credentials(fresh), this.deps.loadSip()]);
    } catch (e) {
      if (gen === this.gen) this.connectFailed(e instanceof DialerCredentialsError ? e.code : 'network', e instanceof DialerCredentialsError ? e.message : '');
      return;
    }
    if (gen !== this.gen) return; // נותק בינתיים
    this.host = c.host;
    this.set({ callerId: c.callerId });
    let ua: SipUa;
    try {
      ua = new sip.UA({
        sockets: [new sip.WebSocketInterface(c.wsUrl)],
        uri: `sip:${c.username}@${c.host}`,
        ha1: c.ha1,
        realm: c.realm,
        register_expires: 300,
        session_timers: false,
      });
    } catch { this.connectFailed('no-account', 'פרטי השלוחה שהתקבלו מימות המשיח לא תקינים'); return; }
    this.ua = ua;
    ua.on('registered', () => {
      if (ua !== this.ua) return;
      this.registered = this.everRegistered = true;
      this.renewed = this.rejoin = false;
      this.attempt = this.drops = 0;
      if (!this.call) this.set({ state: 'ready', canRetry: false, ...(this.note ? { message: '' } : {}) });
      this.note = false;
    });
    ua.on('disconnected', () => { // ‏JsSIP מתחבר שוב לבד
      if (ua !== this.ua) return;
      this.registered = false;
      this.drops++;
      if (this.call?.incoming && !this.call.answeredAt) this.hangup(); // אין דרך לדעת שהמתקשר ויתר
      if (this.call) return;
      const blocked = !this.everRegistered && this.drops === 3; // פעם אחת, לא בכל ניסיון
      if (blocked) this.note = true;
      this.set({ state: 'offline', ...(blocked ? { message: 'אין חיבור לשרת השיחות של ימות המשיח. אם האינטרנט מסונן, צריך לאשר אותו אצל חברת הסינון' } : {}) });
    });
    ua.on('registrationFailed', (e) => {
      if (ua !== this.ua) return;
      this.registered = false;
      const status = e.response?.status_code ?? 0;
      if (this.call) { this.rejoin = true; return; } // לא נוגעים בשיחה פעילה — מתחברים מחדש כשהיא נגמרת
      this.ua = null;
      ua.stop();
      this.set({ state: 'offline' });
      if ([401, 403, 404, 407].includes(status)) {
        if (!this.renewed) { this.renewed = true; void this.connect(true); return; } // אולי החשבון הוחלף בימות
        this.connectFailed('yemot-refused', 'ימות המשיח לא אישרה את החיבור של השלוחה שלך');
        return;
      }
      this.connectFailed('network', '');
    });
    ua.on('newRTCSession', ({ originator, session }) => {
      if (ua !== this.ua || originator === 'local' || !session) return;
      if (this.call) { session.terminate({ status_code: 486 }); return; } // כבר בשיחה ⇒ תפוס
      const number = normalizeDial(session.remote_identity.uri.user);
      this.begin(true, number);
      this.attach(session);
      this.set({ state: 'incoming' });
      this.ring();
      this.deps.onIncoming(number);
    });
    ua.start();
    // השרת התחבר אבל לא אישר את ההרשמה ⇒ לא נשארים תלויים לנצח
    this.timer = setTimeout(() => {
      if (ua !== this.ua || this.view.state !== 'connecting') return;
      this.ua = null;
      ua.stop();
      this.connectFailed('network', '');
    }, 30_000);
  }

  /** לחיצה על «ניסיון חוזר» — אם גם הוא נכשל, אומרים את זה מיד. */
  retry(): void { this.attempt = 2; void this.connect(true); }

  private connectFailed(code: string, message: string) {
    const plan = failurePlan(code);
    if (plan === 'quiet') { this.set({ state: 'offline', message: '', canRetry: false }); return; }
    if (plan === 'tell') { this.note = true; this.set({ state: 'offline', message, canRetry: true, needsMail: code === 'unverified' }); return; }
    // תקלת-רשת: בשקט בפעמיים הראשונות, ואז מספרים לעובד/ת — וממשיכים לנסות
    const wait = retryDelay(this.attempt++);
    if (this.attempt === 3) this.note = true;
    this.set({ state: 'offline', ...(this.attempt === 3 ? { message: message || 'החיוג מהדפדפן לא מתחבר. ממשיכים לנסות, ובינתיים הכפתורים עובדים כרגיל', canRetry: true } : {}) });
    const gen = this.gen;
    this.timer = setTimeout(() => { if (gen === this.gen) void this.connect(); }, wait);
  }

  disconnect(): void {
    this.gen++;
    clearTimeout(this.timer);
    this.rejoin = false;
    this.hangup();
    const ua = this.ua;
    this.ua = null;
    this.registered = this.everRegistered = this.renewed = false;
    this.attempt = this.drops = 0;
    ua?.stop();
    this.set(PHONE_IDLE);
  }

  /* ── פעולות ── */
  get canDial(): boolean { return this.registered && !!this.ua; }
  get busy(): boolean { return !!this.call; }

  /** נקרא מתוך לחיצה של העובד/ת — אחרת הדפדפן חוסם את הקול. */
  async dial(raw: string): Promise<void> {
    const number = normalizeDial(raw);
    if (this.call) { this.set({ message: 'יש כבר שיחה פעילה' }); return; }
    if (!isIsraeliDial(number) || !this.registered) { this.set({ message: 'אי אפשר לחייג עכשיו מהדפדפן' }); return; }
    const call = this.begin(false, number);
    this.set({ state: 'calling' });
    if (!(await this.openMic(call))) return;
    if (!this.ua) { this.finish(call, 'החייגן התנתק'); return; }
    try {
      this.attach(this.ua.call(`sip:${number}@${this.host}`, this.media(call)));
    } catch { this.finish(call, NO_WEBRTC); }
  }

  async answer(): Promise<void> {
    const call = this.call;
    if (this.view.state !== 'incoming' || !call || call.answering) return;
    call.answering = true;
    call.stopRing();
    if (!(await this.openMic(call))) return;
    try { call.session?.answer(this.media(call)); } catch { call.reason = NO_WEBRTC; this.hangup(); this.finish(call, NO_WEBRTC); }
  }

  hangup(): void {
    const call = this.call;
    if (!call) return;
    if (!call.session) { this.finish(call, 'השיחה בוטלה'); return; } // עוד מחכים למיקרופון
    try { call.session.terminate(); } catch { this.finish(call, call.reason || 'השיחה הסתיימה'); }
  }

  toggleMute(): void {
    const muted = !this.view.muted;
    const session = this.call?.session;
    if (!session) return;
    // דרך JsSIP ולא ישירות על המיקרופון: אחרת המתנה וחזרה ממנה היו מדליקות אותו בשקט
    if (muted) session.mute({ audio: true }); else session.unmute({ audio: true });
    this.set({ muted });
  }

  dismiss(): void { this.set({ message: '', canRetry: false, needsMail: false }); }
  /** הודעה מהמסך (למשל "הקישור נשלח"). */
  tell(message: string): void { this.note = false; this.set({ message, needsMail: false }); }

  /* ── פנימי ── */
  private begin(incoming: boolean, number: string): Call {
    const call: Call = { incoming, number, answeredAt: 0, session: null, mic: null, answering: false, reason: '', stopRing: () => {}, stops: [] };
    this.call = call;
    this.note = false;
    this.set({ number, answeredAt: 0, muted: false, message: '', canRetry: false });
    return call;
  }
  private media(call: Call) {
    return { mediaStream: call.mic, mediaConstraints: { audio: true, video: false }, pcConfig: { iceServers: [] } };
  }
  private audioCtx(): AudioContext {
    this.ctx ??= new AudioContext();
    if (this.ctx.state === 'suspended') void this.ctx.resume().catch(() => {});
    return this.ctx;
  }

  private async openMic(call: Call): Promise<boolean> {
    this.audioCtx();
    try {
      if (!navigator.mediaDevices) throw new Error('אין גישה למיקרופון בדפדפן הזה');
      const mic = await navigator.mediaDevices.getUserMedia({ audio: true });
      if (this.call !== call) { mic.getTracks().forEach((t) => t.stop()); return false; } // בוטל בינתיים
      call.mic = mic;
      return true;
    } catch (e) {
      if (this.call !== call) return false;
      const err = e as Error;
      const reason = MIC_ERRORS[err.name] ?? err.message;
      if (call.session) { call.reason = reason; call.session.terminate({ status_code: 480 }); } else this.finish(call, reason);
      return false;
    }
  }

  private attach(session: SipSession) {
    const call = this.call!;
    call.session = session;
    const onPeer = (pc: RTCPeerConnection) => pc.addEventListener('track', (e) => {
      const stream = e.streams[0] ?? new MediaStream([e.track]);
      this.audio.srcObject = stream;
      void this.audio.play().catch(() => { if (this.call === call) this.set({ message: 'הדפדפן חסם את הקול. לוחצים פעם אחת בדף' }); });
      call.stops.push(watchBusyTone(this.audioCtx(), stream, {
        needed: () => (call.answeredAt ? 11 : 8), // זהירות גדולה יותר אחרי מענה
        onBusy: () => { call.reason = call.answeredAt ? 'הצד השני ניתק' : 'תפוס, או שאין מענה'; session.terminate(); },
      }));
    });
    if (session.connection) onPeer(session.connection);
    else session.on('peerconnection', (e) => e.peerconnection && onPeer(e.peerconnection));

    // איסוף-הכתובות של הדפדפן עלול להימשך שניות ארוכות — לא מחכים לסופו
    let ice: ReturnType<typeof setTimeout> | undefined;
    session.on('icecandidate', (e) => { clearTimeout(ice); ice = setTimeout(() => e.ready?.(), 600); });
    session.on('progress', () => { if (this.call === call && !call.incoming) this.set({ state: 'ringing' }); });
    session.on('confirmed', () => {
      if (this.call !== call || call.answeredAt) return;
      call.answeredAt = Date.now();
      this.set({ state: 'active', answeredAt: call.answeredAt });
      this.checkSound(call, session);
    });
    session.on('ended', () => this.finish(call, call.reason || 'השיחה הסתיימה'));
    session.on('failed', (e) => this.finish(call, call.reason || failReason({ incoming: call.incoming, cause: e.cause, status: e.message?.status_code })));
  }

  /** סינון-אינטרנט יכול לאשר את החיבור ולחסום את הקול: אומרים את זה במקום להשאיר שקט. */
  private checkSound(call: Call, session: SipSession) {
    const t = setTimeout(() => {
      void session.connection?.getStats().then((stats) => {
        let packets = 0;
        stats.forEach((r: { type?: string; packetsReceived?: number }) => { if (r.type === 'inbound-rtp') packets += r.packetsReceived ?? 0; });
        if (!packets && this.call === call) this.set({ message: 'לא מגיע קול מהצד השני. ייתכן שהסינון או חומת האש חוסמים שיחות קול' });
      }).catch(() => {});
    }, 6000);
    call.stops.push(() => clearTimeout(t));
  }

  /** צלצול לשיחה נכנסת. בלי לחיצה קודמת בדף הדפדפן משתיק אותו — והסרגל עדיין מוצג. */
  private ring() {
    const call = this.call!;
    const ctx = this.audioCtx();
    const beep = () => {
      if (ctx.state !== 'running') return;
      const o = ctx.createOscillator(), g = ctx.createGain();
      o.frequency.value = 660;
      g.gain.value = 0.12;
      o.connect(g).connect(ctx.destination);
      o.start();
      o.stop(ctx.currentTime + 0.9);
    };
    beep();
    const t = setInterval(beep, 2600);
    call.stopRing = () => clearInterval(t);
  }

  private finish(call: Call, reason: string) {
    if (this.call !== call) return;
    this.call = null;
    call.stopRing();
    call.stops.forEach((f) => f());
    call.mic?.getTracks().forEach((t) => t.stop()); // מכבה את נורית המיקרופון
    this.audio.srcObject = null;
    this.set({ state: this.idleState(), answeredAt: 0, muted: false, message: reason });
    if (!this.rejoin) return;
    this.rejoin = this.registered = false;
    const ua = this.ua;
    this.ua = null;
    ua?.stop();
    if (ua) void this.connect();
  }
}
