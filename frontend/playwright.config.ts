import {defineConfig} from '@playwright/test';
export default defineConfig({testDir:'./tests',timeout:60000,workers:1,use:{baseURL:'http://127.0.0.1:3000',channel:process.env.STARK_BROWSER_CHANNEL||(process.platform==='win32'?'msedge':'chromium'),viewport:{width:1440,height:1100},screenshot:'only-on-failure'},reporter:'list',outputDir:process.env.STARK_TEST_OUTPUT||'test-results'});
