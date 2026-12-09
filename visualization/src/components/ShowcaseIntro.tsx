import "../styles/showcase.css";

export type ShowcaseTrack = "original" | "cm5";

const repo = "https://github.com/KADHIRAVANEG/OMA";
const assetRoot = import.meta.env.BASE_URL + "figures/";

const tracks = [
  {
    id: "original",
    number: "01",
    label: "Architecture study",
    title: "The optical motherboard",
    body: "Explore a full motherboard concept that keeps power and control electrical, while testing which data paths might move to light.",
    action: "Open original OMA view",
  },
  {
    id: "cm5",
    number: "02",
    label: "Prototype direction",
    title: "The Raspberry Pi carrier",
    body: "Start with a working Compute Module 5 and study one optical expansion link on a proposed carrier. A printable fit gauge checks the enclosure, not the circuitry.",
    action: "Open Pi carrier view",
  },
] as const;

export function ShowcaseIntro({
  onExplore,
}: {
  onExplore: (track?: ShowcaseTrack) => void;
}) {
  return (
    <div className="research-showcase">
      <header className="research-nav research-shell">
        <a className="research-wordmark" href="./">
          <span className="research-mark" aria-hidden="true">
            ◈
          </span>
          <span>
            OMA <small>Research</small>
          </span>
        </a>
        <nav aria-label="Research showcase">
          <a href="#research-paths">Research paths</a>
          <a href={repo}>Source on GitHub</a>
        </nav>
      </header>

      <section
        className="research-hero research-shell"
        aria-labelledby="showcase-title"
      >
        <div>
          <p className="research-eyebrow">
            <i /> Independent hardware research <span>2026</span>
          </p>
          <h1 id="showcase-title">
            What belongs on <em>an optical</em> motherboard?
          </h1>
          <p className="research-dek">
            OMA studies where light can carry data across a motherboard, and
            where copper still makes more sense.
          </p>
          <div className="research-hero-actions">
            <button className="research-primary" onClick={() => onExplore()}>
              Open the 3D workbench <span aria-hidden="true">↓</span>
            </button>
            <a href={repo + "/blob/main/docs/research/matched-link.md"}>
              Read the benchmark method
            </a>
          </div>
        </div>
        <figure className="research-hero-visual">
          <img
            src={assetRoot + "oma-exploded.webp"}
            alt="Exploded OMA design, with the component plane above cyan optical routes and the amber electrical plane."
            width={1600}
            height={1080}
            fetchPriority="high"
          />
          <figcaption>
            <span>FIG. 01</span> Original Blender assembly{" "}
            <strong>Concept only</strong>
          </figcaption>
        </figure>
      </section>

      <section
        id="research-paths"
        className="research-tracks research-shell"
        aria-labelledby="research-paths-heading"
      >
        <div className="research-section-heading">
          <p className="research-eyebrow">
            <i /> Research paths
          </p>
          <h2 id="research-paths-heading">Two paths into the same question.</h2>
        </div>
        <div className="research-branch-grid">
          {tracks.map((track) => (
            <article
              key={track.id}
              className={"research-track research-track-" + track.id}
            >
              <div className="research-track-index">
                <span>{track.number}</span>
                {track.label}
              </div>
              <h3>{track.title}</h3>
              <p>{track.body}</p>
              <button onClick={() => onExplore(track.id)}>
                {track.action} <span aria-hidden="true">↓</span>
              </button>
            </article>
          ))}
        </div>
        <aside className="research-evidence" aria-label="Evidence status">
          <div>
            <strong>What’s built</strong>
            <span>Blender models and a reproducible simulation benchmark.</span>
          </div>
          <div>
            <strong>What’s not proven</strong>
            <span>
              No fabricated optical motherboard or measured speed or energy
              advantage.
            </span>
          </div>
        </aside>
      </section>
    </div>
  );
}
