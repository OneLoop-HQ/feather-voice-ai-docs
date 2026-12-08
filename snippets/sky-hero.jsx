// Brand graphics from featherhq.com (see https://featherhq.com/theme):
// a painted sky with the "square signal" halftone on top. Squares always mean
// voice; on a sky they are white. Sky colours live in style.css (.fh-sky-*).

// Halftone of squares that swells like speech. Ported from the website's
// canvas. Draws one still frame when the reader prefers reduced motion, and
// pauses while the canvas is off screen.
export const SquareSignal = ({ cell = 8, reach = 0.42, speed = 1, rate = 1, seed = 1, ink = "255,255,255" }) => {
  const ref = useRef(null);

  useEffect(() => {
    const canvas = ref.current;
    const ctx = canvas && canvas.getContext("2d");
    if (!ctx) return undefined;

    const still = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    let width = 0;
    let height = 0;
    let frame = 0;
    let last = 0;
    let visible = true;
    let phase = 3.1 * seed;

    const draw = () => {
      ctx.clearRect(0, 0, width, height);
      const cols = Math.ceil(width / cell);
      const rows = Math.ceil(height / cell);
      const mid = height / 2;
      for (let c = 0; c < cols; c++) {
        const x = c * cell + cell / 2;
        const u = x / width;
        const edge = Math.min(1, u / 0.08, (1 - u) / 0.08);
        const wave =
          0.65 * (Math.sin(0.018 * x * rate - 1.6 * phase) * Math.sin(0.0047 * x * rate + 0.42 * phase + seed)) +
          0.35 * Math.sin(0.0071 * x * rate + 0.9 * phase + 2.3 * seed);
        const level = Math.pow(0.12 + 0.88 * Math.max(0, wave), 1.25);
        const spread = Math.max(0.6 * cell, height * reach * level * Math.max(0, edge));
        for (let r = 0; r < rows; r++) {
          const y = r * cell + cell / 2;
          let f = Math.exp(-1.6 * Math.pow(Math.abs(y - mid) / spread, 2));
          f *= 0.82 + 0.18 * Math.sin(0.11 * y + 0.045 * x - 2.6 * phase);
          const size = cell * (0.07 + 0.79 * Math.min(1, f));
          if (size < 0.6) continue;
          ctx.fillStyle = `rgba(${ink},${(0.1 + 0.9 * Math.min(1, f)).toFixed(3)})`;
          ctx.fillRect(x - size / 2, y - size / 2, size, size);
        }
      }
    };

    const resize = () => {
      const box = canvas.getBoundingClientRect();
      const dpr = Math.min(2, window.devicePixelRatio || 1);
      width = box.width;
      height = box.height;
      canvas.width = Math.round(width * dpr);
      canvas.height = Math.round(height * dpr);
      ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
      draw();
    };

    const tick = (now) => {
      const dt = Math.min(0.05, (now - (last || now)) / 1000);
      last = now;
      phase += dt * speed;
      draw();
      if (visible) frame = requestAnimationFrame(tick);
    };

    const onScreen = new IntersectionObserver(([entry]) => {
      visible = entry.isIntersecting;
      cancelAnimationFrame(frame);
      if (visible && !still) {
        last = 0;
        frame = requestAnimationFrame(tick);
      }
    });
    const onResize = new ResizeObserver(resize);
    onScreen.observe(canvas);
    onResize.observe(canvas);
    resize();

    return () => {
      cancelAnimationFrame(frame);
      onScreen.disconnect();
      onResize.disconnect();
    };
  }, [cell, reach, speed, rate, seed, ink]);

  return <canvas ref={ref} aria-hidden="true" className="fh-signal" />;
};

// Painted sky panel with the square signal. `sky` is one of dawn, noon,
// golden, dusk, night. Children render as the panel's text.
export const SkyHero = ({ sky = "noon", kicker, children }) => (
  <div className={`fh-sky fh-sky-${sky} fh-hero not-prose`}>
    <div className="fh-sky-weave" aria-hidden="true" />
    <div className="fh-sky-grain" aria-hidden="true" />
    <SquareSignal cell={8} reach={0.42} speed={0.6} seed={2} />
    <div className="fh-hero-text">
      {kicker ? <div className="fh-hero-kicker">{kicker}</div> : null}
      {children}
    </div>
  </div>
);
