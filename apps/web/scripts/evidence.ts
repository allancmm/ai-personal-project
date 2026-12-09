import { mkdir, rename, rm } from 'node:fs/promises'
import { isAbsolute, join, relative, resolve, sep } from 'node:path'
import { pathToFileURL } from 'node:url'
import { parseArgs } from 'node:util'
import { chromium, type Page } from 'playwright'

export interface EvidenceFlowContext {
  page: Page
  capture: (name: string) => Promise<void>
}

interface EvidenceFlow {
  run: (context: EvidenceFlowContext) => Promise<void>
}

interface Viewport {
  name: string
  width: number
  height: number
}

const DESKTOP: Viewport = { name: 'desktop', width: 1280, height: 800 }
const MOBILE: Viewport = { name: 'mobile', width: 390, height: 844 }

const isEvidenceFlow = (value: unknown): value is EvidenceFlow =>
  typeof value === 'object' && value !== null && 'run' in value && typeof value.run === 'function'

const isInside = (parent: string, child: string) => {
  const path = relative(parent, child)
  return path !== '' && path !== '..' && !path.startsWith(`..${sep}`) && !isAbsolute(path)
}

const slugify = (path: string) => path.replace(/[^a-z0-9]+/gi, '-').replace(/^-|-$/g, '') || 'root'

const loadFlow = async (flowPath: string | undefined) => {
  if (!flowPath) return undefined
  const flowModule: unknown = await import(pathToFileURL(resolve(flowPath)).href)
  if (!isEvidenceFlow(flowModule)) throw new Error(`${flowPath} must export an async run({ page, capture }) function`)
  return flowModule
}

interface CaptureOptions {
  baseUrl: string
  outDir: string
  paths: string[]
  flow: EvidenceFlow | undefined
}

const captureViewport = async (viewport: Viewport, options: CaptureOptions) => {
  const browser = await chromium.launch()
  const videoDir = join(options.outDir, `.video-${viewport.name}`)
  const context = await browser.newContext({
    baseURL: options.baseUrl,
    viewport: { width: viewport.width, height: viewport.height },
    recordVideo: { dir: videoDir, size: { width: viewport.width, height: viewport.height } },
  })
  const page = await context.newPage()
  let shot = 0
  const capture = async (name: string) => {
    shot += 1
    const file = join(options.outDir, `${viewport.name}-${String(shot).padStart(2, '0')}-${slugify(name)}.png`)
    await page.screenshot({ path: file, fullPage: true })
    console.log(file)
  }

  try {
    for (const path of options.paths) {
      await page.goto(path, { waitUntil: 'networkidle' })
      await capture(path)
    }
    if (options.flow) await options.flow.run({ page, capture })
  } finally {
    await context.close()
    await browser.close()
    const video = await page.video()?.path()
    if (video) {
      const videoFile = join(options.outDir, `${viewport.name}-recording.webm`)
      await rename(video, videoFile)
      console.log(videoFile)
    }
    await rm(videoDir, { recursive: true, force: true })
  }
}

const main = async () => {
  const { values, positionals } = parseArgs({
    allowPositionals: true,
    options: {
      'base-url': { type: 'string', default: process.env.EVIDENCE_BASE_URL ?? 'http://localhost:5173' },
      out: { type: 'string', default: 'output/evidence' },
      flow: { type: 'string' },
      mobile: { type: 'boolean', default: false },
    },
  })
  const flow = await loadFlow(values.flow)
  const paths = positionals.length > 0 || flow ? positionals : ['/']
  const outDir = resolve(values.out)
  if (!isInside(resolve('output'), outDir)) {
    throw new Error(`--out must be a folder inside output/, got ${values.out}`)
  }
  if (values.flow && isInside(outDir, resolve(values.flow))) {
    throw new Error(`--flow must be outside ${values.out}, which is cleared on every run`)
  }
  await rm(outDir, { recursive: true, force: true })
  await mkdir(outDir, { recursive: true })

  const viewports = values.mobile ? [DESKTOP, MOBILE] : [DESKTOP]
  for (const viewport of viewports) {
    await captureViewport(viewport, { baseUrl: values['base-url'], outDir, paths, flow })
  }
}

main().catch((error: unknown) => {
  console.error(error instanceof Error ? error.message : error)
  process.exit(1)
})
