export async function requestJson(path: string, options?: RequestInit): Promise<unknown> {
  const response = await fetch(`/api${path}`, options)

  if (!response.ok) {
    throw new Error(`API request failed (${response.status})`)
  }

  return response.json()
}
