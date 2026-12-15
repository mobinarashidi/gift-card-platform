import { useEffect, useRef, useState } from 'react'
import { createPortal } from 'react-dom'
import { PrintableGiftCard } from './PrintableGiftCard'
import type { PrintableGiftCardProps } from './PrintableGiftCard'

export type DownloadGiftCard = (sheet: HTMLElement) => Promise<void>

export function GiftCardPrintDialog({ card, title, onClose, downloadGiftCard }: PrintableGiftCardProps & {
  onClose: () => void
  downloadGiftCard: DownloadGiftCard
}) {
  const dialog = useRef<HTMLDialogElement>(null)
  const sheet = useRef<HTMLElement>(null)
  const downloadingRef = useRef(false)
  const [downloading, setDownloading] = useState(false)
  const [downloadError, setDownloadError] = useState(false)

  async function download() {
    if (!sheet.current || downloadingRef.current) return
    downloadingRef.current = true
    setDownloading(true)
    setDownloadError(false)
    try {
      await downloadGiftCard(sheet.current)
    } catch {
      setDownloadError(true)
    } finally {
      downloadingRef.current = false
      setDownloading(false)
    }
  }

  useEffect(() => {
    const element = dialog.current
    element?.showModal()
    return () => element?.close()
  }, [])

  return createPortal(
    <dialog ref={dialog} aria-label="Gift card preview" onCancel={(event) => {
      event.preventDefault()
      if (!downloadingRef.current) onClose()
    }} className="m-auto max-h-[90dvh] w-[calc(100%-2rem)] max-w-lg overflow-auto rounded-2xl bg-white p-5 text-ink shadow-xl backdrop:bg-ink/50 sm:p-7">
      <PrintableGiftCard card={card} title={title} sheetRef={sheet} />
      {downloadError && (
        <p role="alert" className="error-message mt-4">Could not create the PDF. Try again.</p>
      )}
      <div className="mt-5 flex flex-wrap justify-end gap-2 border-t border-line pt-4">
        <button type="button" className="secondary-button" disabled={downloading} onClick={onClose}>Close</button>
        <button type="button" className="primary-button" disabled={downloading} onClick={() => void download()}>
          {downloading ? 'Preparing PDF…' : 'Download PDF'}
        </button>
      </div>
    </dialog>,
    document.body,
  )
}
