import {defineConfig} from '@playwright/test';
export default defineConfig({testDir:'./hosted-tests',timeout:180000,expect:{timeout:30000},workers:1,use:{baseURL:process.env.STARK_TEST_URL||'http://127.0.0.1:3002',channel:process.env.STARK_BROWSER_CHANNEL||(process.platform==='win32'?'msedge':'chromium'),viewport:{width:1440,height:1000}},reporter:'list',outputDir:'hosted-test-results'});
