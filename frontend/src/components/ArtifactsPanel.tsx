import { apiUrl } from "../api";
import type { ArtifactItem } from "../types";

interface Props {
  artifacts: ArtifactItem[];
  onPreview: (item: ArtifactItem) => void;
}

export function ArtifactsPanel({ artifacts, onPreview }: Props) {
  return (
    <section className="panel">
      <div className="section-header">
        <div>
          <h2>Generated Artifacts</h2>
          <p>Live files under artifacts/ served by FastAPI</p>
        </div>
        <span className="badge">{artifacts.length} files</span>
      </div>

      <div className="artifacts-list">
        {artifacts.map((item) => (
          <div key={item.name} className="artifact-row">
            <span className="artifact-name" title={item.path}>
              {item.name}
            </span>
            <div className="artifact-actions">
              <span className="artifact-size">{item.size_bytes.toLocaleString()} B</span>
              <button
                type="button"
                className="link-btn"
                onClick={() => onPreview(item)}
              >
                Preview
              </button>
              <a
                className="link-btn"
                href={apiUrl(item.url)}
                target="_blank"
                rel="noreferrer"
              >
                Raw
              </a>
            </div>
          </div>
        ))}
      </div>
    </section>
  );
}
