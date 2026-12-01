/**
 * ConnectedAppsSection.jsx
 * Connected Applications management section on the Account page.
 *
 * Provides:
 * - GitHub integration status display (connected vs. disconnected)
 * - Connect GitHub button with OAuth redirect initiation
 * - GitHub account profile preview (avatar, username, link to profile, repo count, connected date)
 * - Disconnect GitHub button with confirmation and clean state refresh
 * - URL query parameter detection (?connected=github&status=success|cancelled|error)
 */

import { useState, useEffect, useCallback } from "react";
import { useSearchParams } from "react-router-dom";
import {
  Loader2,
  Shield,
  ExternalLink,
  Calendar,
  FolderGit2,
  CheckCircle2,
  AlertCircle,
  Trash2,
} from "lucide-react";

import SettingsCard from "./SettingsCard";
import AlertBanner from "../auth/AlertBanner";
import {
  getGitHubConnectionStatus,
  getGitHubAuthorizeUrl,
  disconnectGitHub,
} from "../../services/api";

function formatDate(dateStr) {
  if (!dateStr) return "—";
  try {
    return new Date(dateStr).toLocaleDateString("en-IN", {
      day: "numeric",
      month: "short",
      year: "numeric",
    });
  } catch {
    return dateStr;
  }
}

export default function ConnectedAppsSection() {
  const [searchParams, setSearchParams] = useSearchParams();

  const [status, setStatus] = useState(null);
  const [loading, setLoading] = useState(true);
  const [connecting, setConnecting] = useState(false);
  const [disconnecting, setDisconnecting] = useState(false);
  const [showConfirmDisconnect, setShowConfirmDisconnect] = useState(false);
  const [error, setError] = useState("");
  const [success, setSuccess] = useState("");

  /**
   * Fetch latest GitHub connection status from backend.
   */
  const fetchStatus = useCallback(async () => {
    try {
      setLoading(true);
      const data = await getGitHubConnectionStatus();
      setStatus(data);
    } catch (err) {
      // If endpoint fails to load, do not block the page; gracefully default to disconnected
      console.warn("Could not load GitHub connection status:", err);
      setStatus({ connected: false });
    } finally {
      setLoading(false);
    }
  }, []);

  /**
   * Initial fetch on mount.
   */
  useEffect(() => {
    fetchStatus();
  }, [fetchStatus]);

  /**
   * Handle OAuth redirect query parameters:
   * e.g. /account?connected=github&status=success|cancelled|error&error_code=...
   */
  useEffect(() => {
    const connectedParam = searchParams.get("connected");
    const statusParam = searchParams.get("status");
    const errorCode = searchParams.get("error_code");

    if (connectedParam === "github") {
      if (statusParam === "success") {
        setSuccess("GitHub account connected successfully! You can now ask CricketGPT about your repositories.");
        setError("");
        fetchStatus();
      } else if (statusParam === "cancelled") {
        setError("GitHub connection was cancelled.");
        setSuccess("");
      } else if (statusParam === "error") {
        const desc = errorCode ? ` (${errorCode})` : "";
        setError(`Failed to connect GitHub account${desc}. Please try again.`);
        setSuccess("");
      }

      // Clean query parameters from URL without reloading
      const nextParams = new URLSearchParams(searchParams);
      nextParams.delete("connected");
      nextParams.delete("status");
      nextParams.delete("error_code");
      setSearchParams(nextParams, { replace: true });
    }
  }, [searchParams, setSearchParams, fetchStatus]);

  /**
   * Start OAuth flow by requesting authorization URL from backend.
   */
  const handleConnect = async () => {
    setConnecting(true);
    setError("");
    setSuccess("");
    try {
      const data = await getGitHubAuthorizeUrl();
      if (data?.authorization_url) {
        // Redirect browser to GitHub OAuth authorization page
        window.location.href = data.authorization_url;
      } else {
        throw new Error("Invalid authorization URL received from server.");
      }
    } catch (err) {
      setError(err?.message || "Failed to initiate GitHub authorization.");
      setConnecting(false);
    }
  };

  /**
   * Disconnect GitHub account and purge stored credentials.
   */
  const handleDisconnect = async () => {
    setDisconnecting(true);
    setError("");
    setSuccess("");
    try {
      await disconnectGitHub();
      setSuccess("GitHub account disconnected successfully.");
      setStatus({ connected: false });
      setShowConfirmDisconnect(false);
    } catch (err) {
      setError(err?.message || "Failed to disconnect GitHub account.");
    } finally {
      setDisconnecting(false);
    }
  };

  const isConnected = Boolean(status?.connected);

  return (
    <SettingsCard
      title="Connected Apps"
      description="Manage third-party tools and services connected to your CricketGPT account."
    >
      <div className="flex flex-col gap-4">
        {/* Notifications */}
        <AlertBanner message={error} variant="error" />
        <AlertBanner message={success} variant="success" />

        {/* GitHub Integration Card */}
        <div className="rounded-2xl border border-white/15 bg-white/5 p-5 sm:p-6 transition-all duration-200 hover:border-white/20">
          <div className="flex flex-col sm:flex-row sm:items-start justify-between gap-5">
            {/* Left: Icon, Name, and Status */}
            <div className="flex items-start gap-4">
              <div className="w-12 h-12 rounded-xl bg-white/10 border border-white/15 flex items-center justify-center flex-shrink-0 text-white shadow-inner">
                {/* GitHub Mark SVG */}
                <svg width="26" height="26" viewBox="0 0 24 24" aria-hidden="true" fill="currentColor">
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
              </div>

              <div>
                <div className="flex items-center gap-2.5 flex-wrap">
                  <h3 className="text-white font-bold text-base sm:text-lg">GitHub</h3>
                  {loading ? (
                    <span className="inline-block w-20 h-5 rounded-full bg-white/10 animate-pulse" />
                  ) : isConnected ? (
                    <span className="inline-flex items-center gap-1.5 px-2.5 py-0.5 rounded-full text-xs font-semibold bg-emerald-500/15 text-emerald-400 border border-emerald-500/30">
                      <span className="w-1.5 h-1.5 rounded-full bg-emerald-400 animate-pulse" />
                      Connected
                    </span>
                  ) : (
                    <span className="inline-flex items-center gap-1.5 px-2.5 py-0.5 rounded-full text-xs font-medium bg-white/10 text-white/50 border border-white/15">
                      <span className="w-1.5 h-1.5 rounded-full bg-white/40" />
                      Not connected
                    </span>
                  )}
                </div>

                <p className="text-blue-100/60 text-xs sm:text-sm mt-1 max-w-xl">
                  Connect your GitHub account to enable CricketGPT to explore repositories,
                  inspect code, review recent commits, and track issues and pull requests via official MCP.
                </p>
              </div>
            </div>

            {/* Right: Actions */}
            <div className="flex items-center gap-3 sm:self-center flex-shrink-0">
              {loading ? (
                <div className="w-28 h-9 rounded-xl bg-white/10 animate-pulse" />
              ) : isConnected ? (
                showConfirmDisconnect ? (
                  <div className="flex items-center gap-2">
                    <button
                      type="button"
                      onClick={handleDisconnect}
                      disabled={disconnecting}
                      className="flex items-center gap-1.5 px-3.5 py-2 rounded-xl text-xs font-bold
                                 bg-red-500 hover:bg-red-600 text-white shadow-md shadow-red-500/20
                                 transition-all duration-150 active:scale-95 disabled:opacity-50"
                    >
                      {disconnecting && <Loader2 size={13} className="animate-spin" />}
                      Confirm
                    </button>
                    <button
                      type="button"
                      onClick={() => setShowConfirmDisconnect(false)}
                      disabled={disconnecting}
                      className="px-3 py-2 rounded-xl text-xs font-medium text-white/70 hover:text-white
                                 hover:bg-white/10 transition-all duration-150"
                    >
                      Cancel
                    </button>
                  </div>
                ) : (
                  <button
                    type="button"
                    onClick={() => setShowConfirmDisconnect(true)}
                    className="flex items-center gap-2 px-4 py-2 rounded-xl text-xs font-semibold
                               border border-red-500/30 text-red-400 hover:text-red-300 hover:bg-red-500/10
                               transition-all duration-150 active:scale-95"
                  >
                    <Trash2 size={13} />
                    Disconnect
                  </button>
                )
              ) : (
                <button
                  type="button"
                  onClick={handleConnect}
                  disabled={connecting}
                  className="flex items-center gap-2 px-5 py-2.5 rounded-xl text-sm font-bold
                             bg-accent hover:bg-accent-dark text-primary-dark
                             shadow-md shadow-yellow-500/20 transition-all duration-150 active:scale-95
                             disabled:opacity-50 disabled:cursor-not-allowed"
                >
                  {connecting ? (
                    <>
                      <Loader2 size={16} className="animate-spin" />
                      Connecting…
                    </>
                  ) : (
                    <>
                      <svg width="16" height="16" viewBox="0 0 24 24" fill="currentColor">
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
                      Connect GitHub
                    </>
                  )}
                </button>
              )}
            </div>
          </div>

          {/* Connected Details Subsection */}
          {isConnected && (
            <div className="mt-5 pt-5 border-t border-white/10 flex flex-col md:flex-row md:items-center justify-between gap-4">
              {/* Profile identity */}
              <div className="flex items-center gap-3.5">
                {status.avatar_url ? (
                  <img
                    src={status.avatar_url}
                    alt={status.account_username || "GitHub Avatar"}
                    className="w-11 h-11 rounded-full border border-white/20 object-cover shadow-sm"
                  />
                ) : (
                  <div className="w-11 h-11 rounded-full bg-white/10 border border-white/20 flex items-center justify-center text-white font-bold">
                    {(status.account_username || "GH").slice(0, 2).toUpperCase()}
                  </div>
                )}

                <div>
                  <div className="flex items-center gap-2">
                    <span className="text-white font-semibold text-sm">
                      {status.account_display_name || status.account_username}
                    </span>
                    {status.account_username && (
                      <a
                        href={status.profile_url || `https://github.com/${status.account_username}`}
                        target="_blank"
                        rel="noopener noreferrer"
                        className="text-accent hover:text-accent-dark text-xs flex items-center gap-1 font-medium transition-colors"
                      >
                        @{status.account_username}
                        <ExternalLink size={11} />
                      </a>
                    )}
                  </div>

                  <div className="flex items-center gap-3 mt-1 text-xs text-blue-100/60 flex-wrap">
                    {typeof status.public_repos_count === "number" && (
                      <span className="flex items-center gap-1">
                        <FolderGit2 size={12} className="text-blue-300" />
                        {status.public_repos_count} public {status.public_repos_count === 1 ? "repo" : "repos"}
                      </span>
                    )}
                    {status.created_at && (
                      <span className="flex items-center gap-1">
                        <Calendar size={12} className="text-blue-300" />
                        Connected {formatDate(status.created_at)}
                      </span>
                    )}
                  </div>
                </div>
              </div>

              {/* Scope assurance badge */}
              <div className="flex items-center gap-2 self-start md:self-auto px-3 py-1.5 rounded-lg bg-white/5 border border-white/10 text-xs text-blue-100/70">
                <Shield size={13} className="text-emerald-400 flex-shrink-0" />
                <span>Read-only scopes: <code className="text-accent">{status.scope || "read:user, public_repo"}</code></span>
              </div>
            </div>
          )}

          {/* Disconnected Security Assurance */}
          {!isConnected && !loading && (
            <div className="mt-4 pt-4 border-t border-white/8 flex items-center gap-2 text-xs text-blue-100/50">
              <Shield size={13} className="text-blue-300/70 flex-shrink-0" />
              <span>Read-only permissions: CricketGPT only reads public repository information and will never modify, push, or delete code.</span>
            </div>
          )}
        </div>
      </div>
    </SettingsCard>
  );
}
