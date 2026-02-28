import { useEffect, useRef } from "react";

/**
 * Auto-scroll a container element to the bottom whenever
 * the dependency list changes.
 */
export function useAutoScroll<T>(deps: T[]) {
  const ref = useRef<HTMLDivElement>(null);

  useEffect(() => {
    if (ref.current) {
      ref.current.scrollTop = ref.current.scrollHeight;
    }
  }, [deps]);

  return ref;
}
