/* Smooth scroll (Lenis 1.3.26, vendor/). One eased scroll for the whole page, so the scroll-linked motion (the About
   statement, the parallax, the pinned break) follows a soft curve instead of the wheel's steps. Native scroll stays the
   source of truth: sticky, scroll timelines and IntersectionObserver keep working. Not built under reduced motion.
   Nested scrollers (the listboxes, the menu sheet, the photo tracks) keep their own scroll (allowNestedScroll). */
(() => {
  if (!window.Lenis || matchMedia('(prefers-reduced-motion: reduce)').matches) return;
  const lenis = new Lenis({ lerp: 0.085, wheelMultiplier: 0.9, anchors: { offset: 0 }, allowNestedScroll: true, autoToggle: true, autoRaf: true });
  window.lenis = lenis;
})();
