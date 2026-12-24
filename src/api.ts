export class ApiError extends Error {
  constructor(message: string, readonly status: number) {
    super(message)
  }
}

export async function api<T>(path: string, method = 'GET', body?: unknown): Promise<T> {
  const isFile = body instanceof FormData
  let response: Response
  try {
    response = await fetch(`/api${path}`, {
      method,
      headers: body && !isFile ? { 'Content-Type': 'application/json' } : undefined,
      body: isFile ? body : body ? JSON.stringify(body) : undefined,
    })
  } catch {
    throw new ApiError('เชื่อมต่อเซิร์ฟเวอร์ไม่ได้ ตรวจอินเทอร์เน็ตแล้วลองใหม่', 0)
  }
  if (response.status === 204) return undefined as T
  const data = await response.json().catch(() => null)
  if (!response.ok || data === null) {
    const detail = typeof data?.detail === 'string' ? data.detail : 'ระบบขัดข้อง ลองใหม่อีกครั้ง'
    throw new ApiError(detail, response.status)
  }
  return data
}

export const messageOf = (error: unknown) => (error instanceof Error ? error.message : 'ระบบขัดข้อง ลองใหม่อีกครั้ง')
