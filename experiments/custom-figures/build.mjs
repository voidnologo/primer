import {build} from 'vite'
await build({configFile:false,logLevel:'error',define:{'process.env.NODE_ENV':'"production"'},build:{outDir:'out',lib:{entry:'src/runtime.js',formats:['iife'],name:'R',fileName:()=>'runtime.js'}}})
