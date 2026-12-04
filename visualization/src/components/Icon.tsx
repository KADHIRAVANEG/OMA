export function Icon({
  name,
}: {
  name:
    | "reset"
    | "expand"
    | "download"
    | "cube"
    | "layers"
    | "play"
    | "pause"
    | "top"
    | "side";
}) {
  const paths = {
    reset: "M3 10a9 9 0 1 1 2 9 M3 3v7h7",
    expand: "M8 3H3v5m13-5h5v5M3 16v5h5m13-5v5h-5",
    download: "M12 3v12m-5-5 5 5 5-5M4 17v4h16v-4",
    cube: "m12 2 9 5v10l-9 5-9-5V7l9-5Zm0 10v10M3 7l9 5 9-5",
    layers: "m12 3 10 5-10 5L2 8l10-5ZM2 12l10 5 10-5M2 17l10 5 10-5",
    play: "m8 4 12 8-12 8V4Z",
    pause: "M8 4v16M16 4v16",
    top: "M4 4h16v16H4V4Zm8 0v16M4 12h16",
    side: "M3 12h18v7H3v-7Zm3 0V7h12v5",
  };
  return (
    <svg
      width="17"
      height="17"
      viewBox="0 0 24 24"
      fill="none"
      stroke="currentColor"
      strokeWidth="1.5"
      strokeLinecap="round"
      strokeLinejoin="round"
      aria-hidden="true"
    >
      <path d={paths[name]} />
    </svg>
  );
}
