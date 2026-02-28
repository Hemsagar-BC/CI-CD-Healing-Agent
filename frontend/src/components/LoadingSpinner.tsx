import { motion } from "framer-motion";

interface Props {
  size?: number;
  label?: string;
}

export default function LoadingSpinner({ size = 40, label }: Props) {
  return (
    <div className="flex flex-col items-center gap-2">
      <motion.div
        className="rounded-full border-4 border-brand-500/30 border-t-brand-500"
        style={{ width: size, height: size }}
        animate={{ rotate: 360 }}
        transition={{ duration: 0.8, repeat: Infinity, ease: "linear" }}
      />
      {label && (
        <p className="text-sm text-gray-400 animate-pulse">{label}</p>
      )}
    </div>
  );
}
