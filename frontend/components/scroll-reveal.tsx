"use client";

import { motion, useReducedMotion, type HTMLMotionProps } from "framer-motion";

export function ScrollReveal({ children, delay = 0, y = 22, className, ...props }: HTMLMotionProps<"div"> & { delay?: number; y?: number }) {
  const reducedMotion = useReducedMotion();
  return <motion.div initial={reducedMotion ? false : { opacity: 0, y }} whileInView={{ opacity: 1, y: 0 }} viewport={{ once: true, amount: 0.14 }} transition={reducedMotion ? { duration: 0 } : { duration: 0.55, delay, ease: [0.22, 1, 0.36, 1] }} className={className} {...props}>{children}</motion.div>;
}
