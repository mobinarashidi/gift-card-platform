import { readFileSync, readdirSync } from 'node:fs'
import { dirname, relative, resolve, sep } from 'node:path'
import { fileURLToPath } from 'node:url'
import { preProcessFile } from 'typescript'
import { expect, test } from 'vitest'

const sourceRoot = fileURLToPath(new URL('../../src/', import.meta.url))
const allowedLayers: Record<string, string[]> = {
  domain: ['domain'],
  application: ['application', 'domain'],
  infrastructure: ['infrastructure', 'application', 'domain'],
  presentation: ['presentation', 'application', 'domain'],
  app: ['app', 'presentation', 'application', 'domain'],
}

function layerOf(file: string) {
  return relative(sourceRoot, file).split(sep)[0]
}

test('source dependencies point inward outside the composition root', () => {
  const violations: string[] = []
  for (const entry of readdirSync(sourceRoot, { recursive: true, withFileTypes: true })) {
    if (!entry.isFile() || !/\.tsx?$/.test(entry.name)) continue
    const path = resolve(entry.parentPath, entry.name)
    if (path === resolve(sourceRoot, 'main.tsx')) continue
    const layer = layerOf(path)
    const allowed = allowedLayers[layer]
    if (!allowed) {
      violations.push(relative(sourceRoot, path) + ' has no declared layer')
      continue
    }
    const { importedFiles } = preProcessFile(readFileSync(path, 'utf8'), true, true)
    for (const { fileName } of importedFiles) {
      const allowedImport = fileName.startsWith('.')
        ? allowed.includes(layerOf(resolve(dirname(path), fileName)))
        : layer !== 'domain' && layer !== 'application'
      if (!allowedImport) violations.push(relative(sourceRoot, path) + ' imports ' + fileName)
    }
  }
  expect(violations).toEqual([])
})
