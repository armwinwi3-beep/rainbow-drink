

/** ย่อรูปในเบราว์เซอร์ก่อนส่ง เพื่อให้เก็บในฐานข้อมูลได้โดยไม่กินที่ */
export async function shrinkImage(file: File, maxSide = 800): Promise<Blob> {
  const bitmap = await createImageBitmap(file).catch(() => {
    throw new Error('เปิดรูปนี้ไม่ได้ ใช้ไฟล์ JPG, PNG หรือ WebP')
  })
  const scale = Math.min(1, maxSide / Math.max(bitmap.width, bitmap.height))
  const canvas = document.createElement('canvas')
  canvas.width = Math.max(1, Math.round(bitmap.width * scale))
  canvas.height = Math.max(1, Math.round(bitmap.height * scale))
  const context = canvas.getContext('2d')!
  context.fillStyle = '#fff' // JPEG ไม่มีพื้นโปร่งใส
  context.fillRect(0, 0, canvas.width, canvas.height)
  context.drawImage(bitmap, 0, 0, canvas.width, canvas.height)
  bitmap.close()
  return new Promise((resolve, reject) =>
    canvas.toBlob((blob) => (blob ? resolve(blob) : reject(new Error('ย่อรูปไม่สำเร็จ ลองรูปอื่น'))), 'image/jpeg', 0.85),
  )
}
