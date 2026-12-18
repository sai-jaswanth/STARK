import type { NextConfig } from 'next';
if (process.env.VERCEL && !process.env.API_URL) throw new Error('Set the hosted FastAPI API_URL before deploying the frontend');
const config: NextConfig = {
  output: process.env.VERCEL ? undefined : 'standalone',
  async rewrites() { return [{source:'/api/:path*',destination:`${process.env.API_URL || 'http://127.0.0.1:8000'}/:path*`}]; },
};
export default config;
