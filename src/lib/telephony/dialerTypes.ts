/** החוזה מול yemotDialer (functions/yemotDialer.js) — נפרד מהמנוע, כדי ש-cloud.ts לא יגרור אותו. */
export interface DialerCredentials { username: string; ha1: string; realm: string; host: string; wsUrl: string; callerId: string }
/** שגיאת-שרת עם קוד — הקוד קובע אם מציגים הודעה ואם מנסים שוב. */
export class DialerCredentialsError extends Error {
  code: string;
  constructor(code: string, message: string) { super(message); this.code = code; }
}
