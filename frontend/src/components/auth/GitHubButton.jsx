/**
 * GitHubButton.jsx
 * Reusable "Continue with GitHub" button used on Login and Signup pages.
 */

import { Loader2 } from "lucide-react";

export default function GitHubButton({ onClick, loading, disabled }) {
  return (
    <button
      type="button"
      onClick={onClick}
      disabled={disabled || loading}
      className="w-full flex items-center justify-center gap-3 px-4 py-2.5
                 bg-white/10 hover:bg-white/20 border border-white/25 hover:border-white/40
                 rounded-xl text-white text-sm font-semibold
                 transition-all duration-200 active:scale-[0.98]
                 disabled:opacity-50 disabled:cursor-not-allowed"
    >
      {loading ? (
        <Loader2 size={18} className="animate-spin" />
      ) : (
        /* GitHub mark SVG (official) */
        <svg width="18" height="18" viewBox="0 0 24 24" aria-hidden="true" fill="currentColor">
          <path d="M12 0C5.37 0 0 5.37 0 12c0 5.303 3.438 9.8 8.205 11.387.6.113.82-.258.82-.577
                   0-.285-.01-1.04-.015-2.04-3.338.724-4.042-1.61-4.042-1.61-.546-1.387-1.333-1.756
                   -1.333-1.756-1.089-.745.083-.729.083-.729 1.205.084 1.84 1.237 1.84 1.237
                   1.07 1.834 2.807 1.304 3.492.997.108-.775.418-1.305.762-1.605-2.665-.3
                   -5.466-1.332-5.466-5.93 0-1.31.468-2.381 1.236-3.221-.124-.303-.535-1.524
                   .117-3.176 0 0 1.008-.322 3.3 1.23A11.509 11.509 0 0 1 12 5.803c1.02.005
                   2.047.138 3.006.404 2.29-1.552 3.297-1.23 3.297-1.23.653 1.653.242 2.874
                   .118 3.176.77.84 1.235 1.911 1.235 3.221 0 4.609-2.807 5.624-5.479 5.921
                   .43.372.823 1.102.823 2.222 0 1.606-.015 2.896-.015 3.286 0 .322.216.694
                   .825.576C20.565 21.796 24 17.3 24 12c0-6.63-5.37-12-12-12z" />
        </svg>
      )}
      Continue with GitHub
    </button>
  );
}
