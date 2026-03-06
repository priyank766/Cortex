import { useState, useRef, useEffect, useCallback } from 'react';
import ReactMarkdown from 'react-markdown';
import remarkGfm from 'remark-gfm';
import { Prism as SyntaxHighlighter } from 'react-syntax-highlighter';
import { oneDark } from 'react-syntax-highlighter/dist/esm/styles/prism';
import './index.css';
import { useWebSocket } from './hooks/useWebSocket';
import { selectFolder, browseFolder, previewFile, getDrives, getCwd, getConversations, getConversation, deleteConversation } from './utils/api';

// ──────────────────── Clean SVG Icons ────────────────────

function IconSend(props) {
  return (
    <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" {...props}>
      <line x1="22" y1="2" x2="11" y2="13" /><polygon points="22 2 15 22 11 13 2 9 22 2" />
    </svg>
  );
}

function IconFolder(props) {
  return (
    <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" {...props}>
      <path d="M22 19a2 2 0 0 1-2 2H4a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h5l2 3h9a2 2 0 0 1 2 2z" />
    </svg>
  );
}

function IconFile(props) {
  return (
    <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" {...props}>
      <path d="M13 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V9z" /><polyline points="13 2 13 9 20 9" />
    </svg>
  );
}

function IconTerminal(props) {
  return (
    <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" {...props}>
      <polyline points="4 17 10 11 4 5" /><line x1="12" y1="19" x2="20" y2="19" />
    </svg>
  );
}

function IconCheck(props) {
  return (
    <svg width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="3" strokeLinecap="round" strokeLinejoin="round" {...props}>
      <polyline points="20 6 9 17 4 12" />
    </svg>
  );
}

function IconX(props) {
  return (
    <svg width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="3" strokeLinecap="round" strokeLinejoin="round" {...props}>
      <line x1="18" y1="6" x2="6" y2="18" /><line x1="6" y1="6" x2="18" y2="18" />
    </svg>
  );
}

function IconAlert(props) {
  return (
    <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" {...props}>
      <path d="M10.29 3.86L1.82 18a2 2 0 0 0 1.71 3h16.94a2 2 0 0 0 1.71-3L13.71 3.86a2 2 0 0 0-3.42 0z" /><line x1="12" y1="9" x2="12" y2="13" /><line x1="12" y1="17" x2="12.01" y2="17" />
    </svg>
  );
}

function IconSearch(props) {
  return (
    <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" {...props}>
      <circle cx="11" cy="11" r="8" /><line x1="21" y1="21" x2="16.65" y2="16.65" />
    </svg>
  );
}

function IconEdit(props) {
  return (
    <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" {...props}>
      <path d="M11 4H4a2 2 0 0 0-2 2v14a2 2 0 0 0 2 2h14a2 2 0 0 0 2-2v-7" /><path d="M18.5 2.5a2.121 2.121 0 0 1 3 3L12 15l-4 1 1-4 9.5-9.5z" />
    </svg>
  );
}

function IconPlus(props) {
  return (
    <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" {...props}>
      <line x1="12" y1="5" x2="12" y2="19" /><line x1="5" y1="12" x2="19" y2="12" />
    </svg>
  );
}

function IconStop(props) {
  return (
    <svg width="14" height="14" viewBox="0 0 24 24" fill="currentColor" {...props}>
      <rect x="6" y="6" width="12" height="12" rx="2" />
    </svg>
  );
}

function IconLoader(props) {
  return (
    <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" className="icon-spin" {...props}>
      <path d="M21 12a9 9 0 1 1-6.219-8.56" />
    </svg>
  );
}

function IconConnect(props) {
  return (
    <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" {...props}>
      <path d="M10 13a5 5 0 0 0 7.54.54l3-3a5 5 0 0 0-7.07-7.07l-1.72 1.71" /><path d="M14 11a5 5 0 0 0-7.54-.54l-3 3a5 5 0 0 0 7.07 7.07l1.71-1.71" />
    </svg>
  );
}

function IconChevronRight(props) {
  return (
    <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" {...props}>
      <polyline points="9 18 15 12 9 6" />
    </svg>
  );
}

function IconChevronUp(props) {
  return (
    <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" {...props}>
      <polyline points="18 15 12 9 6 15" />
    </svg>
  );
}

function IconHardDrive(props) {
  return (
    <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" {...props}>
      <line x1="22" y1="12" x2="2" y2="12" /><path d="M5.45 5.11L2 12v6a2 2 0 0 0 2 2h16a2 2 0 0 0 2-2v-6l-3.45-6.89A2 2 0 0 0 16.76 4H7.24a2 2 0 0 0-1.79 1.11z" /><line x1="6" y1="16" x2="6.01" y2="16" /><line x1="10" y1="16" x2="10.01" y2="16" />
    </svg>
  );
}

function IconSettings(props) {
  return (
    <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" {...props}>
      <circle cx="12" cy="12" r="3" />
      <path d="M19.4 15a1.65 1.65 0 0 0 .33 1.82l.06.06a2 2 0 0 1-2.83 2.83l-.06-.06a1.65 1.65 0 0 0-1.82-.33 1.65 1.65 0 0 0-1 1.51V21a2 2 0 0 1-4 0v-.09A1.65 1.65 0 0 0 9 19.4a1.65 1.65 0 0 0-1.82.33l-.06.06a2 2 0 0 1-2.83-2.83l.06-.06A1.65 1.65 0 0 0 4.68 15a1.65 1.65 0 0 0-1.51-1H3a2 2 0 0 1 0-4h.09A1.65 1.65 0 0 0 4.6 9a1.65 1.65 0 0 0-.33-1.82l-.06-.06a2 2 0 0 1 2.83-2.83l.06.06A1.65 1.65 0 0 0 9 4.68a1.65 1.65 0 0 0 1-1.51V3a2 2 0 0 1 4 0v.09a1.65 1.65 0 0 0 1 1.51 1.65 1.65 0 0 0 1.82-.33l.06-.06a2 2 0 0 1 2.83 2.83l-.06.06A1.65 1.65 0 0 0 19.4 9a1.65 1.65 0 0 0 1.51 1H21a2 2 0 0 1 0 4h-.09a1.65 1.65 0 0 0-1.51 1z" />
    </svg>
  );
}

function IconGlobe(props) {
  return (
    <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" {...props}>
      <circle cx="12" cy="12" r="10" /><line x1="2" y1="12" x2="22" y2="12" />
      <path d="M12 2a15.3 15.3 0 0 1 4 10 15.3 15.3 0 0 1-4 10 15.3 15.3 0 0 1-4-10 15.3 15.3 0 0 1 4-10z" />
    </svg>
  );
}

// ──────────────── Helpers for smart rendering ────────────────

// Detect if text looks like CSV (has header row with commas and at least 2 data rows)
function looksLikeCSV(text) {
  if (!text || typeof text !== 'string') return false;
  const lines = text.trim().split('\n').filter(l => l.trim());
  if (lines.length < 2) return false;
  const commaCount = (lines[0].match(/,/g) || []).length;
  if (commaCount < 1) return false;
  // Check at least 2 lines have similar comma counts
  const similar = lines.filter(l => Math.abs((l.match(/,/g) || []).length - commaCount) <= 1);
  return similar.length >= Math.min(lines.length, 3);
}

// Parse CSV text into rows
function parseCSV(text) {
  const lines = text.trim().split('\n').filter(l => l.trim());
  return lines.map(line => line.split(',').map(cell => cell.trim()));
}

// Render CSV as a styled HTML table
function CSVTable({ text }) {
  const rows = parseCSV(text);
  if (rows.length === 0) return null;
  const [header, ...dataRows] = rows;
  return (
    <div className="csv-table-wrapper">
      <table className="csv-table">
        <thead>
          <tr>{header.map((h, i) => <th key={i}>{h}</th>)}</tr>
        </thead>
        <tbody>
          {dataRows.map((row, ri) => (
            <tr key={ri}>{row.map((cell, ci) => <td key={ci}>{cell}</td>)}</tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

// Detect diff-like content (lines starting with + or -)
function looksLikeDiff(text) {
  if (!text) return false;
  const lines = text.split('\n');
  const diffLines = lines.filter(l => /^[+-]/.test(l));
  return diffLines.length >= 2;
}

// Map file extensions to language names for syntax highlighting
const EXT_TO_LANG = {
  py: 'python', js: 'javascript', jsx: 'jsx', ts: 'typescript', tsx: 'tsx',
  json: 'json', css: 'css', html: 'html', md: 'markdown', yml: 'yaml',
  yaml: 'yaml', sh: 'bash', bash: 'bash', sql: 'sql', rs: 'rust',
  go: 'go', java: 'java', cpp: 'cpp', c: 'c', rb: 'ruby', csv: 'csv',
  xml: 'xml', toml: 'toml', dockerfile: 'docker', tf: 'hcl',
};

function detectLang(toolName, args) {
  if (!args?.path) return null;
  const ext = args.path.split('.').pop()?.toLowerCase();
  return EXT_TO_LANG[ext] || null;
}

// Simple inline diff viewer
function DiffView({ oldContent, newContent }) {
  const oldLines = (oldContent || '').split('\n');
  const newLines = (newContent || '').split('\n');

  // Build a simple diff by comparing lines
  const diffLines = [];
  const maxLen = Math.max(oldLines.length, newLines.length);

  let oi = 0, ni = 0;
  while (oi < oldLines.length || ni < newLines.length) {
    if (oi < oldLines.length && ni < newLines.length && oldLines[oi] === newLines[ni]) {
      diffLines.push({ type: 'same', content: oldLines[oi] });
      oi++; ni++;
    } else if (oi < oldLines.length && (ni >= newLines.length || !newLines.includes(oldLines[oi]))) {
      diffLines.push({ type: 'removed', content: oldLines[oi] });
      oi++;
    } else if (ni < newLines.length) {
      diffLines.push({ type: 'added', content: newLines[ni] });
      ni++;
    }
  }

  return (
    <div className="diff-view">
      {diffLines.map((line, i) => (
        <div key={i} className={`diff-line diff-${line.type}`}>
          <span className="diff-marker">
            {line.type === 'added' ? '+' : line.type === 'removed' ? '-' : ' '}
          </span>
          <span className="diff-content">{line.content || '\u00A0'}</span>
        </div>
      ))}
    </div>
  );
}

// Smart rendering for tool result content
function ToolResultContent({ result, toolName, args, oldContent, newContent }) {
  if (!result) return null;

  // File modification with diff data → show diff view
  if (oldContent && newContent && toolName === 'file_write') {
    return (
      <div>
        <div style={{ marginBottom: '6px', fontSize: '12px', opacity: 0.7 }}>{result}</div>
        <DiffView oldContent={oldContent} newContent={newContent} />
      </div>
    );
  }

  // CSV content → render as interactive table
  if (looksLikeCSV(result)) {
    return <CSVTable text={result} />;
  }

  // Code file content → syntax highlighted
  const lang = detectLang(toolName, args);
  if (lang && result.length > 20) {
    return (
      <SyntaxHighlighter
        language={lang}
        style={oneDark}
        customStyle={{ margin: 0, borderRadius: '6px', fontSize: '12px', maxHeight: '300px' }}
        wrapLongLines
      >
        {result}
      </SyntaxHighlighter>
    );
  }

  // Default — plain text
  return <>{result}</>;
}

// ReactMarkdown components with syntax highlighting for code blocks
const markdownComponents = {
  code({ node, inline, className, children, ...props }) {
    const match = /language-(\w+)/.exec(className || '');
    if (!inline && match) {
      return (
        <SyntaxHighlighter
          language={match[1]}
          style={oneDark}
          customStyle={{ borderRadius: '6px', fontSize: '13px' }}
          wrapLongLines
          {...props}
        >
          {String(children).replace(/\n$/, '')}
        </SyntaxHighlighter>
      );
    }
    return <code className={className} {...props}>{children}</code>;
  },
  // Render markdown tables with our styled class
  table({ children }) {
    return (
      <div className="csv-table-wrapper">
        <table className="csv-table">{children}</table>
      </div>
    );
  }
};

// ──────────────────── ThinkingBlock ────────────────────

function ThinkingBlock({ messages, isLive }) {
  const [expanded, setExpanded] = useState(isLive); // open while agent is running

  // Auto-collapse when agent finishes (isLive flips to false)
  useEffect(() => {
    if (!isLive) setExpanded(false);
  }, [isLive]);

  // Collect unique tool names called in this block
  const calls = messages.filter(m => m.role === 'tool_call');
  const toolNames = [...new Set(calls.map(m => m.tool_name))];
  const stepCount = calls.length;
  const hasError = messages.some(m => m.role === 'tool_result' && m.is_error);

  // Icon per tool
  const toolIcon = (name) => {
    if (name === 'shell_exec') return <IconTerminal />;
    if (name?.includes('search')) return <IconSearch />;
    return <IconFile />;
  };

  return (
    <div className={`thinking-block ${expanded ? 'expanded' : ''} ${hasError ? 'has-error' : ''}`}>
      <button className="thinking-block-header" onClick={() => setExpanded(v => !v)}>
        <span className="thinking-block-icon">
          {isLive
            ? <span className="thinking-dots-mini"><span /><span /><span /></span>
            : (hasError ? <IconAlert /> : <IconCheck />)
          }
        </span>
        <span className="thinking-block-label">
          {isLive ? 'Thinking...' : `Used ${stepCount} tool${stepCount !== 1 ? 's' : ''}`}
        </span>
        <span className="thinking-block-tools">
          {toolNames.map((name, i) => (
            <span key={i} className="thinking-tool-chip">
              {toolIcon(name)} {name.replace('_', ' ')}
            </span>
          ))}
        </span>
        <span className="thinking-block-chevron">
          <IconChevronRight style={{ transform: expanded ? 'rotate(90deg)' : 'none', transition: 'transform 0.2s' }} />
        </span>
      </button>

      {expanded && (
        <div className="thinking-block-body">
          {(() => {
            let lastCallArgs = null;
            return messages.map((msg) => {
              if (msg.role === 'tool_call') {
                lastCallArgs = msg.arguments;
                return (
                  <div key={msg.id} className="tool-card">
                    <div className="tool-card-header">
                      <span className="tool-icon">{toolIcon(msg.tool_name)}</span>
                      <span className="tool-name">{msg.tool_name}</span>
                      <span className="tool-status-badge running"><IconLoader /> Running</span>
                    </div>
                    <div className="tool-card-body">
                      {msg.tool_name === 'shell_exec'
                        ? `$ ${msg.arguments?.command || ''}`
                        : JSON.stringify(msg.arguments, null, 2)}
                    </div>
                  </div>
                );
              }
              if (msg.role === 'tool_result') {
                const callArgs = lastCallArgs;
                lastCallArgs = null;
                return (
                  <div key={msg.id} className={`tool-card ${msg.is_error ? 'tool-error' : 'tool-success'}`}>
                    <div className="tool-card-header">
                      <span className="tool-icon">{msg.is_error ? <IconX /> : <IconCheck />}</span>
                      <span className="tool-name">{msg.tool_name}</span>
                      <span className={`tool-status-badge ${msg.is_error ? 'failed' : 'done'}`}>
                        {msg.is_error ? 'Failed' : 'Done'}
                      </span>
                    </div>
                    <div className={`tool-card-body ${msg.is_error ? 'error' : ''}`}>
                      <ToolResultContent result={msg.result} toolName={msg.tool_name} args={callArgs} oldContent={msg.old_content} newContent={msg.new_content} />
                    </div>
                  </div>
                );
              }
              return null;
            });
          })()}
        </div>
      )}
    </div>
  );
}

// ──────────────────── Main App ────────────────────

export default function App() {
  // Must be declared before handleFileTreeUpdate
  const folderInfoRef = useRef(null);

  const handleFileTreeUpdate = useCallback(() => {
    if (folderInfoRef.current) {
      browseFolder(folderInfoRef.current.path).then(tree => {
        if (tree.items) setFileTree(tree.items);
      }).catch(() => { });
    }
  }, []);

  const {
    connected,
    messages,
    isThinking,
    isStreaming,
    steps,
    approvalRequest,
    changedFiles,
    conversationId,
    sendMessage,
    sendApproval,
    cancelAgent,
    clearMessages,
    loadConversation,
    sendSettings,
    sandboxStatus,
  } = useWebSocket(handleFileTreeUpdate);

  const [workingDir, setWorkingDir] = useState('');
  const [folderConnected, setFolderConnected] = useState(false);
  const [folderInfo, setFolderInfo] = useState(null);
  // folderInfoRef declared above, near top of component
  const [folderError, setFolderError] = useState('');
  const [fileTree, setFileTree] = useState([]);
  const [previewData, setPreviewData] = useState(null);
  const [showFolderBrowser, setShowFolderBrowser] = useState(false);
  const [conversations, setConversations] = useState([]);
  const [activeConvId, setActiveConvId] = useState(null);
  const [showSettings, setShowSettings] = useState(false);
  const [agentSettings, setAgentSettings] = useState({
    model: '',
    custom_instructions: '',
    auto_approve: false,
    max_iterations: 10,
  });

  const handleSaveSettings = (newSettings) => {
    setAgentSettings(newSettings);
    sendSettings(newSettings);
    setShowSettings(false);
  };

  // Load conversation list on mount
  useEffect(() => {
    getConversations().then(res => {
      if (res.conversations) setConversations(res.conversations);
    }).catch(() => { });
  }, []);

  // Keep local list in sync with new conversations created by WebSocket
  useEffect(() => {
    if (conversationId && !conversations.find(c => c.id === conversationId)) {
      getConversations().then(res => {
        if (res.conversations) setConversations(res.conversations);
      }).catch(() => { });
    }
    if (conversationId) setActiveConvId(conversationId);
  }, [conversationId]);

  const handleConnectFolder = async (path) => {
    const folderPath = path || workingDir.trim();
    if (!folderPath) return;
    setFolderError('');
    try {
      const info = await selectFolder(folderPath);
      if (info.error) {
        setFolderError(info.error);
        setFolderConnected(false);
        return;
      }
      setWorkingDir(info.path);
      setFolderInfo(info);
      folderInfoRef.current = info;
      setFolderConnected(true);
      setShowFolderBrowser(false);
      const tree = await browseFolder(info.path);
      if (tree.items) setFileTree(tree.items);
    } catch {
      setFolderError('Failed to connect to folder');
    }
  };

  const handleFileClick = async (path) => {
    if (!folderInfo) return;
    try {
      const data = await previewFile(path, folderInfo.path);
      if (!data.error) setPreviewData(data);
    } catch (err) {
      console.error('Preview failed:', err);
    }
  };

  const handleNewConversation = () => {
    clearMessages();
    setActiveConvId(null);
  };

  const handleLoadConversation = async (conv) => {
    try {
      const full = await getConversation(conv.id);
      if (full && full.messages) {
        loadConversation(full);
        setActiveConvId(conv.id);
        // If conversation has a working_directory, reconnect folder
        if (full.working_directory && full.working_directory !== folderInfo?.path) {
          handleConnectFolder(full.working_directory);
        }
      }
    } catch (err) {
      console.error('Failed to load conversation:', err);
    }
  };

  const handleDeleteConversation = async (e, convId) => {
    e.stopPropagation();
    try {
      await deleteConversation(convId);
      setConversations(prev => prev.filter(c => c.id !== convId));
      if (activeConvId === convId) {
        clearMessages();
        setActiveConvId(null);
      }
    } catch (err) {
      console.error('Failed to delete conversation:', err);
    }
  };

  useEffect(() => {
    if (folderInfo && changedFiles.length > 0) {
      browseFolder(folderInfo.path).then(tree => {
        if (tree.items) setFileTree(tree.items);
      });
    }
  }, [changedFiles, folderInfo]);

  return (
    <div className="app-layout">
      {/* ═══ Left Sidebar ═══ */}
      <aside className="sidebar-left">
        <div className="sidebar-header">
          <div className="logo">
            <div className="logo-icon">C</div>
            <h1>Cortex</h1>
          </div>
          <button
            className="btn btn-ghost btn-sm settings-btn"
            onClick={() => setShowSettings(true)}
            title="Settings"
          >
            <IconSettings />
          </button>
        </div>

        <div className="folder-selector">
          <label>Working Directory</label>
          <button className="btn-browse" onClick={() => setShowFolderBrowser(true)}>
            <IconFolder />
            <span className="btn-browse-text">
              {folderConnected ? workingDir.split(/[/\\]/).pop() || workingDir : 'Browse folder...'}
            </span>
            <IconChevronRight />
          </button>
          {folderInfo && (
            <div className="folder-info">
              <IconCheck /> {folderInfo.file_count} files ({folderInfo.total_size_mb} MB)
            </div>
          )}
          {folderError && (
            <div className="folder-info error">
              <IconX /> {folderError}
            </div>
          )}
        </div>

        <div className="file-tree">
          {fileTree.length === 0 && folderConnected && (
            <div style={{ padding: '12px 16px', fontSize: 'var(--text-xs)', color: 'var(--text-tertiary)' }}>
              Empty directory
            </div>
          )}
          {fileTree.map((item, i) => {
            const isModified = changedFiles.some(f =>
              f.path.replace(/\\/g, '/').endsWith(item.name)
            );
            return (
              <button
                key={i}
                className={`file-tree-item ${isModified ? 'modified' : ''}`}
                onClick={() => !item.is_dir && handleFileClick(item.path)}
              >
                <span className="icon">
                  {item.is_dir ? <IconFolder /> : <IconFile />}
                </span>
                <span>{item.name}</span>
                {isModified && (
                  <span className="file-modified-dot" />
                )}
              </button>
            );
          })}
        </div>

        <div className="sidebar-footer">
          <button className="btn btn-ghost btn-sm" onClick={handleNewConversation} style={{ width: '100%' }}>
            <IconPlus /> New Conversation
          </button>
          {conversations.length > 0 && (
            <div className="conv-list">
              {conversations.map(conv => (
                <button
                  key={conv.id}
                  className={`conv-item ${activeConvId === conv.id ? 'active' : ''}`}
                  onClick={() => handleLoadConversation(conv)}
                  title={conv.title}
                >
                  <span className="conv-title">{conv.title}</span>
                  <span
                    className="conv-delete"
                    onClick={(e) => handleDeleteConversation(e, conv.id)}
                    title="Delete"
                  >
                    <IconX />
                  </span>
                </button>
              ))}
            </div>
          )}
        </div>
      </aside>

      {/* ═══ Center: Chat Panel ═══ */}
      <main className="main-panel">
        <ChatPanel
          messages={messages}
          isThinking={isThinking}
          isStreaming={isStreaming}
          connected={connected}
          folderConnected={folderConnected}
          workingDir={folderInfo?.path || ''}
          sendMessage={sendMessage}
          cancelAgent={cancelAgent}
          agentSettings={agentSettings}
          sandboxStatus={sandboxStatus}
        />
      </main>

      {/* ═══ Right Sidebar ═══ */}
      <aside className="sidebar-right">
        <div className="sidebar-section">
          <div className="sidebar-section-title">Task Progress</div>
          {steps.length === 0 ? (
            <p className="sidebar-empty">No active tasks</p>
          ) : (
            <div className="step-list">
              {steps.map((step, i) => (
                <div key={i} className="step-item">
                  <div className={`step-icon ${step.status}`}>
                    {step.status === 'done' && <IconCheck />}
                    {step.status === 'failed' && <IconX />}
                    {step.status === 'running' && <IconLoader />}
                  </div>
                  <span>{step.description}</span>
                </div>
              ))}
            </div>
          )}
        </div>

        <div className="sidebar-section">
          <div className="sidebar-section-title">Artifacts</div>
          {changedFiles.length === 0 ? (
            <p className="sidebar-empty">No files modified yet</p>
          ) : (
            <div className="artifact-list">
              {changedFiles.map((file, i) => {
                const name = file.path.split(/[/\\]/).pop();
                return (
                  <button
                    key={i}
                    className="artifact-item"
                    onClick={() => handleFileClick(file.path)}
                  >
                    <span className="artifact-icon">
                      {file.action === 'write' ? <IconFile /> : <IconEdit />}
                    </span>
                    <span className="artifact-name">{name}</span>
                  </button>
                );
              })}
            </div>
          )}
        </div>
      </aside>

      {/* ═══ Settings Modal ═══ */}
      {showSettings && (
        <SettingsModal
          settings={agentSettings}
          onSave={handleSaveSettings}
          onClose={() => setShowSettings(false)}
        />
      )}

      {/* ═══ Approval Modal ═══ */}
      {approvalRequest && (
        <div className="approval-overlay">
          <div className="approval-card">
            <h3><IconAlert style={{ color: 'var(--warning)' }} /> Command Approval Required</h3>
            <p className="approval-desc">
              The agent wants to execute the following command in your workspace:
            </p>
            <div className="command-preview">
              <code>{approvalRequest.command}</code>
            </div>
            <div className="command-meta">
              <span>Directory:</span> {approvalRequest.working_directory}
            </div>
            <div className="approval-actions">
              <button className="btn btn-ghost" onClick={() => sendApproval(false)}>
                Deny
              </button>
              <button className="btn btn-success" onClick={() => sendApproval(true)}>
                <IconCheck /> Approve
              </button>
            </div>
          </div>
        </div>
      )}

      {/* ═══ File Preview Modal ═══ */}
      {previewData && (
        <div className="file-preview-overlay" onClick={() => setPreviewData(null)}>
          <div className="file-preview-card" onClick={e => e.stopPropagation()}>
            <div className="file-preview-header">
              <h3><IconFile style={{ marginRight: 8 }} /> {previewData.name}</h3>
              <button className="btn btn-ghost btn-sm" onClick={() => setPreviewData(null)}>
                <IconX />
              </button>
            </div>
            <div className="file-preview-content">{previewData.content}</div>
          </div>
        </div>
      )}

      {/* ═══ Folder Browser Modal ═══ */}
      {showFolderBrowser && (
        <FolderBrowserModal
          onSelect={handleConnectFolder}
          onClose={() => setShowFolderBrowser(false)}
          initialPath={workingDir || ''}
        />
      )}
    </div>
  );
}


// ──────────────────── Chat Panel Component ────────────────────

function ChatPanel({ messages, isThinking, isStreaming, connected, folderConnected, workingDir, sendMessage, cancelAgent, sandboxStatus }) {
  const [input, setInput] = useState('');
  const messagesEndRef = useRef(null);
  const textareaRef = useRef(null);

  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [messages, isThinking]);

  useEffect(() => {
    if (textareaRef.current) {
      textareaRef.current.style.height = 'auto';
      textareaRef.current.style.height = Math.min(textareaRef.current.scrollHeight, 200) + 'px';
    }
  }, [input]);

  const handleSend = () => {
    if (!input.trim() || !folderConnected || isThinking || isStreaming) return;
    sendMessage(input.trim(), workingDir);
    setInput('');
  };

  const handleKeyDown = (e) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault();
      handleSend();
    }
  };

  return (
    <div className="chat-panel">
      <div className="chat-header">
        <span className="chat-header-title">
          {folderConnected ? workingDir : 'Select a folder to begin'}
        </span>
        <div className="connection-badge">
          <div className={`connection-dot ${connected ? 'connected' : ''}`} />
          {connected ? 'Connected' : 'Reconnecting...'}
        </div>
      </div>

      {/* Sandbox status toast */}
      {sandboxStatus && (
        <div className={`sandbox-status-bar ${sandboxStatus.state}`}>
          <span>{sandboxStatus.message}</span>
        </div>
      )}

      <div className="chat-messages">
        {messages.length === 0 && !isThinking && (
          <div className="empty-state">
            <div className="empty-icon-container">
              <svg width="48" height="48" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1" strokeLinecap="round" strokeLinejoin="round" style={{ opacity: 0.25 }}>
                <path d="M21 15a2 2 0 0 1-2 2H7l-4 4V5a2 2 0 0 1 2-2h14a2 2 0 0 1 2 2z" />
              </svg>
            </div>
            <h2>Cortex Agent</h2>
            <p>
              Connect a folder and describe your task. I can read, write, and organize files,
              run commands, search through code, and help you build things.
            </p>
            <div className="quick-hints">
              {[
                '"Organize files by type"',
                '"Create a CSV from this data"',
                '"Find all TODO comments"',
                '"Summarize this project"',
                '"Search the web for..."',
              ].map((hint, i) => (
                <button
                  key={i}
                  className="hint-chip"
                  disabled={!folderConnected}
                  onClick={() => {
                    if (folderConnected) {
                      // strip surrounding quotes for auto-send
                      const text = hint.replace(/^"|"$/g, '');
                      sendMessage(text, workingDir);
                    }
                  }}
                  title={folderConnected ? `Send: ${hint}` : 'Connect a folder first'}
                >
                  {hint}
                </button>
              ))}
            </div>
          </div>
        )}

        {/* Group messages: tool_call/tool_result pairs → ThinkingBlock */}
        {(() => {
          const groups = [];
          let i = 0;
          while (i < messages.length) {
            const msg = messages[i];
            if (msg.role === 'tool_call' || msg.role === 'tool_result') {
              // Collect all consecutive tool messages into one group
              const toolMsgs = [];
              while (i < messages.length &&
                (messages[i].role === 'tool_call' || messages[i].role === 'tool_result')) {
                toolMsgs.push(messages[i]);
                i++;
              }
              // Next message (if any) — if it's assistant text, block is done and should auto-collapse
              const nextIsAssistant = i < messages.length && messages[i].role === 'assistant';
              groups.push(
                <ThinkingBlock
                  key={toolMsgs[0].id}
                  messages={toolMsgs}
                  isLive={!nextIsAssistant && isThinking}
                />
              );
            } else if (msg.role === 'user') {
              groups.push(
                <div key={msg.id} className="msg msg-user">
                  <div className="msg-bubble">{msg.content}</div>
                </div>
              );
              i++;
            } else if (msg.role === 'assistant') {
              groups.push(
                <div key={msg.id} className="msg msg-assistant">
                  <div className="msg-bubble">
                    <ReactMarkdown remarkPlugins={[remarkGfm]} components={markdownComponents}>
                      {msg.content}
                    </ReactMarkdown>
                    {msg.streaming && <span className="streaming-cursor" />}
                  </div>
                </div>
              );
              i++;
            } else if (msg.role === 'error') {
              groups.push(
                <div key={msg.id} className="msg msg-error">
                  <div className="msg-bubble">
                    <IconAlert style={{ marginRight: 6, verticalAlign: 'middle' }} />
                    {msg.content}
                  </div>
                </div>
              );
              i++;
            } else {
              i++;
            }
          }
          return groups;
        })()}

        {isThinking && (
          <div className="thinking-indicator">
            <div className="thinking-dots">
              <span /><span /><span />
            </div>
            <span>Processing...</span>
          </div>
        )}

        <div ref={messagesEndRef} />
      </div>

      <div className="chat-input-area">
        <div className="chat-input-wrapper">
          <textarea
            ref={textareaRef}
            value={input}
            onChange={(e) => setInput(e.target.value)}
            onKeyDown={handleKeyDown}
            placeholder={folderConnected ? "Describe your task..." : "Connect a folder to start..."}
            disabled={!folderConnected}
            rows={1}
          />
          {(isThinking || isStreaming) ? (
            <button className="send-btn stop" onClick={cancelAgent} title="Stop">
              <IconStop />
            </button>
          ) : (
            <button
              className="send-btn"
              onClick={handleSend}
              disabled={!input.trim() || !folderConnected}
              title="Send message"
            >
              <IconSend />
            </button>
          )}
        </div>
        <div className="input-hint">
          Press Enter to send · Shift+Enter for new line
        </div>
      </div>
    </div>
  );
}


// ──────────────────── Folder Browser Modal ────────────────────

function FolderBrowserModal({ onSelect, onClose, initialPath }) {
  const [currentPath, setCurrentPath] = useState('');
  const [items, setItems] = useState([]);
  const [drives, setDrives] = useState([]);
  const [loading, setLoading] = useState(true);
  const [manualPath, setManualPath] = useState('');
  const [showDrives, setShowDrives] = useState(true);

  // navigateTo MUST be defined before useEffect (const is not hoisted)
  const navigateTo = async (path) => {
    setLoading(true);
    try {
      const res = await browseFolder(path);
      if (res.items) {
        setItems(res.items.filter(item => item.is_dir));
        setCurrentPath(res.current_path || path);
        setManualPath(res.current_path || path);
        setShowDrives(false);
        localStorage.setItem('cortex_last_folder', res.current_path || path);
      } else {
        // Bad path — clear and show drives
        localStorage.removeItem('cortex_last_folder');
        const dRes = await getDrives();
        setDrives(dRes.drives || []);
        setShowDrives(true);
      }
    } catch (e) {
      console.error('Browse failed:', e);
      localStorage.removeItem('cortex_last_folder');
      try {
        const dRes = await getDrives();
        setDrives(dRes.drives || []);
        setShowDrives(true);
      } catch { /* ignore */ }
    }
    setLoading(false);
  };

  // On mount: start at initialPath's parent (if connected), else fetch home dir
  useEffect(() => {
    (async () => {
      try {
        let startPath = '';
        if (initialPath) {
          // Navigate to parent of connected folder so it's visible + selectable
          const parts = initialPath.replace(/\\/g, '/').split('/').filter(Boolean);
          if (parts.length > 1) {
            parts.pop();
            const parent = parts.join('/');
            startPath = parent.includes(':') ? parent + '/' : '/' + parent;
          } else {
            startPath = initialPath;
          }
        } else {
          // Default: user's home directory
          const res = await getCwd();
          startPath = res.path || '';
        }

        if (startPath) {
          await navigateTo(startPath);
        } else {
          const res = await getDrives();
          setDrives(res.drives || []);
          setLoading(false);
        }
      } catch {
        setLoading(false);
      }
    })();
  }, []);


  const goUp = () => {
    if (!currentPath) return;
    const parts = currentPath.replace(/\\/g, '/').split('/').filter(Boolean);
    if (parts.length <= 1) {
      // Back to drives
      setShowDrives(true);
      setCurrentPath('');
      setManualPath('');
      setItems([]);
      return;
    }
    parts.pop();
    const parent = parts.join('/');
    // Handle Windows drive letters like C:
    const parentPath = parent.includes(':') ? parent + '/' : '/' + parent;
    navigateTo(parentPath);
  };

  const handleManualGo = () => {
    if (manualPath.trim()) navigateTo(manualPath.trim());
  };

  const pathParts = currentPath ? currentPath.replace(/\\/g, '/').split('/').filter(Boolean) : [];

  return (
    <div className="folder-browser-overlay" onClick={onClose}>
      <div className="folder-browser-card" onClick={e => e.stopPropagation()}>
        <div className="folder-browser-header">
          <h3><IconFolder style={{ marginRight: 8 }} /> Select Folder</h3>
          <button className="btn btn-ghost btn-sm" onClick={onClose}>
            <IconX />
          </button>
        </div>

        {/* Path input */}
        <div className="folder-browser-path-bar">
          <input
            type="text"
            value={manualPath}
            onChange={(e) => setManualPath(e.target.value)}
            onKeyDown={(e) => e.key === 'Enter' && handleManualGo()}
            placeholder="Enter path or browse below..."
          />
          <button className="btn btn-primary btn-sm" onClick={handleManualGo}>
            Go
          </button>
        </div>

        {/* Breadcrumb */}
        {!showDrives && (
          <div className="folder-browser-breadcrumb">
            <button className="breadcrumb-item" onClick={() => { setShowDrives(true); setCurrentPath(''); setItems([]); }}>
              <IconHardDrive /> Drives
            </button>
            {pathParts.map((part, i) => {
              const partPath = pathParts.slice(0, i + 1).join('/');
              const fullPath = partPath.includes(':') ? partPath + '/' : '/' + partPath;
              return (
                <span key={i} className="breadcrumb-sep-group">
                  <IconChevronRight style={{ opacity: 0.3, width: 10, height: 10 }} />
                  <button className="breadcrumb-item" onClick={() => navigateTo(fullPath)}>
                    {part}
                  </button>
                </span>
              );
            })}
          </div>
        )}

        {/* Content */}
        <div className="folder-browser-list">
          {loading ? (
            <div className="folder-browser-loading"><IconLoader /> Loading...</div>
          ) : showDrives ? (
            drives.map((drive, i) => (
              <button key={i} className="folder-browser-item" onClick={() => navigateTo(drive.path)}>
                <IconHardDrive />
                <span>{drive.name}</span>
                <IconChevronRight style={{ marginLeft: 'auto', opacity: 0.3 }} />
              </button>
            ))
          ) : items.length === 0 ? (
            <div className="folder-browser-empty">No subfolders</div>
          ) : (
            <>
              <button className="folder-browser-item folder-browser-up" onClick={goUp}>
                <IconChevronUp />
                <span>Go Up</span>
              </button>
              {items.map((item, i) => (
                <button key={i} className="folder-browser-item" onClick={() => navigateTo(item.path)}>
                  <IconFolder />
                  <span>{item.name}</span>
                  <IconChevronRight style={{ marginLeft: 'auto', opacity: 0.3 }} />
                </button>
              ))}
            </>
          )}
        </div>

        {/* Actions */}
        <div className="folder-browser-actions">
          <span className="folder-browser-selected">
            {currentPath ? currentPath : 'No folder selected'}
          </span>
          <button
            className="btn btn-primary"
            disabled={!currentPath}
            onClick={() => onSelect(currentPath)}
          >
            Select This Folder
          </button>
        </div>
      </div>
    </div>
  );
}
function SettingsModal({ settings, onSave, onClose }) {
  const [draft, setDraft] = useState({ ...settings });

  const MODELS = [
    { value: '', label: 'Default (from .env)' },
    { value: 'gemini-2.0-flash', label: 'Gemini 2.0 Flash (fast)' },
    { value: 'gemini-1.5-pro', label: 'Gemini 1.5 Pro (powerful)' },
    { value: 'gemini-2.0-pro-exp', label: 'Gemini 2.0 Pro Exp (experimental)' },
  ];

  return (
    <div className="settings-overlay" onClick={onClose}>
      <div className="settings-card" onClick={e => e.stopPropagation()}>
        <div className="settings-header">
          <h3>
            <IconSettings style={{ marginRight: 8 }} />
            Agent Settings
          </h3>
          <button className="btn btn-ghost btn-sm" onClick={onClose}><IconX /></button>
        </div>

        <div className="settings-body">
          {/* Model */}
          <div className="settings-field">
            <label>Model</label>
            <select
              value={draft.model}
              onChange={e => setDraft({ ...draft, model: e.target.value })}
            >
              {MODELS.map(m => <option key={m.value} value={m.value}>{m.label}</option>)}
            </select>
          </div>

          {/* Custom Instructions */}
          <div className="settings-field">
            <label>Custom Instructions</label>
            <p className="settings-hint">Tell the agent how to behave, what to focus on, or any constraints.</p>
            <textarea
              rows={5}
              placeholder="e.g. Always use TypeScript. Add JSDoc comments to every function. Prefer functional programming."
              value={draft.custom_instructions}
              onChange={e => setDraft({ ...draft, custom_instructions: e.target.value })}
            />
          </div>

          {/* Max Iterations */}
          <div className="settings-field">
            <label>Max Tool Calls per Response <span className="settings-badge">{draft.max_iterations}</span></label>
            <p className="settings-hint">How many tool call cycles the agent can run before it must stop and respond.</p>
            <input
              type="range"
              min={1} max={20} step={1}
              value={draft.max_iterations}
              onChange={e => setDraft({ ...draft, max_iterations: Number(e.target.value) })}
            />
          </div>

          {/* Auto-approve */}
          <div className="settings-field settings-toggle-row">
            <div>
              <label>Auto-approve Shell Commands</label>
              <p className="settings-hint">Skip the approval dialog for shell commands. Only enable in trusted folders.</p>
            </div>
            <button
              className={`toggle-btn ${draft.auto_approve ? 'on' : ''}`}
              onClick={() => setDraft({ ...draft, auto_approve: !draft.auto_approve })}
            >
              {draft.auto_approve ? 'ON' : 'OFF'}
            </button>
          </div>
        </div>

        <div className="settings-footer">
          <button className="btn btn-ghost" onClick={onClose}>Cancel</button>
          <button className="btn btn-primary" onClick={() => onSave(draft)}>Save Settings</button>
        </div>
      </div>
    </div>
  );
}
