import { useRef, useState } from 'react'
import { Upload } from 'lucide-react'
import { motion } from 'framer-motion'

interface Props {
  accept: string
  label: string
  hint: string
  onFile: (file: File) => void
  disabled?: boolean
}

export default function UploadZone({ accept, label, hint, onFile, disabled }: Props) {
  const inputRef = useRef<HTMLInputElement>(null)
  const [drag, setDrag] = useState(false)

  const handleFiles = (files: FileList | null) => {
    if (files && files[0]) onFile(files[0])
  }

  return (
    <motion.div
      whileHover={{ scale: disabled ? 1 : 1.01 }}
      onClick={() => !disabled && inputRef.current?.click()}
      onDragOver={(e) => { e.preventDefault(); setDrag(true) }}
      onDragLeave={() => setDrag(false)}
      onDrop={(e) => { e.preventDefault(); setDrag(false); handleFiles(e.dataTransfer.files) }}
      className={`card cursor-pointer p-10 text-center transition-colors ${
        drag ? 'border-accent bg-accent/5' : ''
      } ${disabled ? 'opacity-50 cursor-not-allowed' : ''}`}
      style={{ borderStyle: 'dashed', borderWidth: 2 }}
    >
      <Upload className="mx-auto mb-3 opacity-50" size={40} />
      <p className="font-semibold">{label}</p>
      <p className="mt-1 text-xs opacity-60">{hint}</p>
      <input ref={inputRef} type="file" accept={accept} hidden disabled={disabled}
        onChange={(e) => handleFiles(e.target.files)} />
    </motion.div>
  )
}
