import type { Metadata } from 'next';
import './globals.css';
export const metadata: Metadata = {title:'STARK — Investigate the unknown', description:'A citation-first forensic intelligence workspace. Trace the claim. Challenge the account.'};
export default function RootLayout({children}:{children:React.ReactNode}) { return <html lang="en"><body>{children}</body></html>; }
