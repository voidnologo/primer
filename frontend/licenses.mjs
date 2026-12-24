// Writes ../tools/lesson_page.licenses.txt: the notices of everything built into the page.
import { readdirSync, readFileSync, writeFileSync } from 'node:fs'

const lock = JSON.parse(readFileSync('package-lock.json', 'utf8'))
const out = Object.entries(lock.packages)
  .filter(([path, p]) => path && !p.dev && !p.optional)
  .map(([path, p]) => {
    const file = readdirSync(path).find((f) => /^licen[cs]e/i.test(f))
    const words = file ? readFileSync(`${path}/${file}`, 'utf8').trim() : '(no license file in the package)'
    return `${path.split('node_modules/').at(-1)} ${p.version} (${p.license})\n\n${words}\n`
  })
writeFileSync('../tools/lesson_page.licenses.txt', out.join('\n' + '-'.repeat(80) + '\n\n'))
