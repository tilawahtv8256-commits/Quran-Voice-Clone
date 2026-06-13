import { createRoot } from "react-dom/client";
import App from "./App";
import "./index.css";

// The Replit cartographer plugin (injected at dev time) can throw non-Error
// values internally, which the @replit/vite-plugin-runtime-error-modal catches
// and displays as a false crash overlay. We intercept both error and
// unhandledrejection events in capture phase (before the overlay plugin's
// bubble-phase listener) and suppress them when they are not real app errors.
window.addEventListener(
  "error",
  (evt) => {
    // Suppress null/non-Error script errors that originate from injected
    // Replit plugin scripts (e.g. cartographer), not from app code.
    if (evt.error == null || !(evt.error instanceof Error)) {
      evt.stopImmediatePropagation();
    }
  },
  true // capture phase — runs before the overlay plugin's bubble-phase listener
);

window.addEventListener(
  "unhandledrejection",
  (evt) => {
    if (!(evt.reason instanceof Error)) {
      evt.preventDefault();
      evt.stopImmediatePropagation();
    }
  },
  true
);

createRoot(document.getElementById("root")!).render(<App />);
