import React from "react";
import { createRoot } from "react-dom/client";
import { App } from "./App";
import { applyTheme, readTheme } from "./shell/theme";
import "./styles/tokens.css";

// Apply the stored theme before the first paint so a dark-theme launch never
// flashes the light canvas. `system` removes the attribute and lets the
// prefers-color-scheme block decide.
applyTheme(readTheme(window.localStorage));

const rootEl = document.getElementById("root");
if (!rootEl) {
  throw new Error("index.html is missing #root");
}

createRoot(rootEl).render(
  <React.StrictMode>
    <App />
  </React.StrictMode>,
);
