const POINTS_PER_MM = 72 / 25.4
const PAGE_WIDTH = 148 * POINTS_PER_MM
const PAGE_HEIGHT = 210 * POINTS_PER_MM
const MARGIN = 14 * POINTS_PER_MM

export async function downloadGiftCardPdf(sheet: HTMLElement): Promise<void> {
  const [{ toPng }, { PDFDocument }] = await Promise.all([
    import('html-to-image'),
    import('pdf-lib'),
  ])
  await document.fonts.ready
  const image = await toPng(sheet, { backgroundColor: '#ffffff', pixelRatio: 3 })
  const pdf = await PDFDocument.create()
  pdf.setTitle('Gift card')

  const page = pdf.addPage([PAGE_WIDTH, PAGE_HEIGHT])
  const card = await pdf.embedPng(image)
  const scale = Math.min(
    (PAGE_WIDTH - 2 * MARGIN) / card.width,
    (PAGE_HEIGHT - 2 * MARGIN) / card.height,
  )
  const width = card.width * scale
  const height = card.height * scale
  page.drawImage(card, {
    x: (PAGE_WIDTH - width) / 2,
    y: PAGE_HEIGHT - MARGIN - height,
    width,
    height,
  })

  const bytes = new Uint8Array(await pdf.save())
  const url = URL.createObjectURL(new Blob([bytes], { type: 'application/pdf' }))
  const link = document.createElement('a')
  link.href = url
  link.download = 'gift-card.pdf'
  document.body.append(link)
  try {
    link.click()
  } finally {
    link.remove()
    window.setTimeout(() => URL.revokeObjectURL(url), 1000)
  }
}
