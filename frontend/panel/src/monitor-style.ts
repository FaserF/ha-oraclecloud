import { css } from "lit";
export const monitorStyle = css`
  :host {
    container-type: inline-size;
    display: block;
    color: var(--primary-text-color);
    font-size: 14px;
  }
  article,
  figure {
    background: var(--card-background-color, #fff);
    border: 1px solid var(--divider-color, #ddd);
    border-radius: 14px;
    padding: 16px;
    margin: 0 0 14px;
    overflow-wrap: anywhere;
  }
  header,
  nav {
    display: flex;
    align-items: center;
    gap: 8px;
    flex-wrap: wrap;
    margin-bottom: 12px;
  }
  strong {
    font-size: 19px;
    margin-inline-end: auto;
  }
  span,
  button {
    background: var(--secondary-background-color, #eee);
    border: 0;
    border-radius: 22px;
    color: inherit;
    font: inherit;
    padding: 7px 13px;
  }
  button {
    cursor: pointer;
  }
  button:disabled {
    opacity: 0.45;
    cursor: default;
  }
  .on {
    background: #d6f6e7;
    color: #09683b;
  }
  button[aria-pressed="true"] {
    background: #1967d2;
    color: white;
  }
  section,
  aside,
  footer {
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(min(100%, 165px), 1fr));
    gap: 13px;
    margin: 14px 0;
  }
  section {
    border-top: 1px solid var(--divider-color, #ddd);
    padding-top: 15px;
  }
  aside {
    background: var(--secondary-background-color, #eee);
    padding: 14px;
    border-radius: 10px;
  }
  small {
    font-size: 13px;
    color: var(--secondary-text-color, #666);
  }
  b {
    display: block;
    font-size: 16px;
    margin-top: 5px;
  }
  aside b {
    font-size: 20px;
  }
  progress,
  svg {
    width: 100%;
    display: block;
    margin-top: 8px;
    accent-color: #4285ef;
  }
  footer {
    grid-template-columns: repeat(auto-fit, minmax(min(100%, 240px), 1fr));
  }
  figure {
    margin: 0;
    padding: 12px;
  }
  svg {
    height: 94px;
    background: repeating-linear-gradient(
      transparent 0 30px,
      var(--divider-color, #ddd) 30px 31px
    );
  }
  a {
    color: var(--primary-color, #168ac2);
  }

  section {
    grid-template-columns: repeat(3, minmax(0, 1fr));
    gap: 10px;
    margin: 10px 0;
    padding-top: 10px;
  }
  section b {
    font-size: 14px;
    overflow-wrap: break-word;
  }
  aside {
    background: color-mix(in srgb, currentColor 4%, transparent);
    padding: 11px;
    gap: 8px;
  }
  aside.metrics,
  .memory {
    grid-template-columns: repeat(5, minmax(0, 1fr));
  }
  aside b {
    font-size: clamp(14px, 1.9cqw, 19px);
    font-variant-numeric: tabular-nums;
  }
  footer {
    grid-template-columns: repeat(4, minmax(0, 1fr));
    gap: 8px;
  }
  figure {
    padding: 9px;
  }
  figure strong {
    font-size: 15px;
  }
  table {
    border-collapse: collapse;
    width: 100%;
    font-variant-numeric: tabular-nums;
  }
  td,
  th {
    text-align: right;
    padding: 6px 3px;
    border-bottom: 1px solid var(--divider-color, #ddd);
  }
  td:first-child,
  th:first-child {
    text-align: left;
  }
  td:nth-child(2) {
    color: #0b977d;
  }
  td:nth-child(3) {
    color: #4285ef;
  }
  nav {
    margin: 8px 0;
  }
  nav button {
    max-width: 100%;
    overflow-wrap: anywhere;
  }

  .hosts {
    margin: 0 0 10px;
    gap: 6px;
  }
  .hosts button {
    display: inline-flex;
    align-items: center;
    gap: 7px;
    border-radius: 9px;
    padding: 8px 13px;
    font-weight: 500;
  }
  .hosts i {
    width: 7px;
    height: 7px;
    border-radius: 50%;
    background: #9ca3af;
    flex: none;
  }
  .hosts i.live {
    background: #18aa79;
  }
  .hosts [aria-pressed="true"] i.live {
    background: #9dffdb;
  }
  .instance > header {
    margin: 0;
    gap: 10px;
  }
  .instance > header:first-child strong {
    font-size: 18px;
  }
  .controls {
    margin: 0;
    gap: 5px;
  }
  .instance button,
  .instance span {
    font-size: 13px;
    padding: 6px 11px;
  }
  .facts {
    gap: 9px 16px;
    margin: 12px 0;
  }
  .facts > div {
    display: flex;
    flex-wrap: wrap;
    align-items: baseline;
    gap: 2px 8px;
  }
  .facts b {
    margin: 0;
    font-size: 13px;
    font-weight: 550;
  }
  .facts small {
    font-size: 12px;
  }
  .instance aside {
    margin: 0;
    padding: 10px 12px;
  }
  .instance .memory {
    border-radius: 10px 10px 0 0;
  }
  .instance .metrics {
    border-radius: 0 0 10px 10px;
    border-top: 1px solid var(--divider-color, #ddd);
    margin-bottom: 14px;
  }
  .instance aside b {
    margin-top: 3px;
    font-size: clamp(14px, 1.8cqw, 18px);
  }
  .instance .missing b {
    font-size: 13px;
    color: var(--secondary-text-color);
    font-weight: 400;
  }
  .instance progress {
    height: 5px;
    border: 0;
    border-radius: 6px;
    overflow: hidden;
    appearance: none;
  }
  progress::-webkit-progress-bar {
    background: var(--divider-color, #ddd);
  }
  progress::-webkit-progress-value {
    background: #4285ef;
  }
  .memory progress {
    accent-color: #9564db;
  }
  .memory progress::-webkit-progress-value {
    background: #9564db;
  }
  .history strong {
    font-size: 16px;
  }
  .history button {
    padding: 5px 10px;
  }
  footer {
    margin: 10px 0;
  }
  figure header {
    gap: 3px;
    margin: 0 0 5px;
  }
  figure small {
    font-size: 11px;
    font-variant-numeric: tabular-nums;
  }
  .axis {
    display: flex;
    justify-content: space-between;
    margin-top: 5px;
  }
  figure {
    position: relative;
  }
  figure svg {
    cursor: crosshair;
  }
  figure output {
    position: absolute;
    bottom: 26px;
    left: 50%;
    transform: translateX(-50%);
    white-space: nowrap;
    pointer-events: none;
    color: white;
    background: #14233de6;
    padding: 4px 8px;
    border-radius: 6px;
    font-variant-numeric: tabular-nums;
    font-size: 12px;
  }
  button:focus-visible {
    outline: 2px solid var(--primary-color, #1967d2);
    outline-offset: 2px;
  }
  figure svg {
    height: 82px;
    margin: 0;
  }
  @container (max-width:960px) {
    .facts > div {
      display: block;
    }
    .facts b {
      margin-top: 3px;
    }
  }
  @container (min-width:850px) {
    .facts {
      grid-template-columns: 1.12fr 1.15fr 0.88fr;
    }
  }
  @container (max-width:620px) {
    .controls {
      width: 100%;
    }
    .hosts {
      flex-wrap: nowrap;
      overflow: auto;
    }
    .hosts button {
      flex: none;
    }
    .instance aside > div:last-child {
      grid-column: 1/-1;
    }
  }
  @container (max-width:760px) {
    section,
    aside.metrics,
    .memory,
    footer {
      grid-template-columns: repeat(2, minmax(0, 1fr));
    }
  }
  @container (max-width:460px) {
    section,
    footer {
      grid-template-columns: 1fr;
    }
    table {
      font-size: 12px;
    }
    article {
      padding: 10px;
    }
  }
`;
