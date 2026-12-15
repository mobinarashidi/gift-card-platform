export function CardGridSkeleton({ label }: { label: string }) {
  return (
    <div role="status">
      <span className="sr-only">{label}</span>
      <ul aria-hidden className="grid gap-6 sm:grid-cols-2 lg:grid-cols-3">
        {[0, 1, 2].map((slot) => (
          <li key={slot} className="aspect-[1.586] rounded-2xl bg-line motion-safe:animate-pulse" />
        ))}
      </ul>
    </div>
  )
}
