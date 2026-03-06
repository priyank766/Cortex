/**
 * WebSocket hook for real-time agent communication.
 */
import { useState, useRef, useCallback, useEffect } from 'react';

const WS_URL = 'ws://localhost:8000/ws/chat';

export function useWebSocket(onFileTreeUpdate) {
  const [connected, setConnected] = useState(false);
  const [messages, setMessages] = useState([]);
  const [isThinking, setIsThinking] = useState(false);
  const [isStreaming, setIsStreaming] = useState(false);
  const [steps, setSteps] = useState([]);
  const [approvalRequest, setApprovalRequest] = useState(null);
  const [changedFiles, setChangedFiles] = useState([]);
  const [conversationId, setConversationId] = useState(null);
  const [sandboxStatus, setSandboxStatus] = useState(null);  // latest sandbox log line
  const wsRef = useRef(null);
  const reconnectTimeout = useRef(null);

  const connect = useCallback(() => {
    if (wsRef.current?.readyState === WebSocket.OPEN) return;

    const ws = new WebSocket(WS_URL);

    ws.onopen = () => {
      console.log('[WS] Connected');
      setConnected(true);
    };

    ws.onclose = () => {
      console.log('[WS] Disconnected');
      setConnected(false);
      setIsThinking(false);
      setIsStreaming(false);
      // Auto-reconnect after 2s
      reconnectTimeout.current = setTimeout(connect, 2000);
    };

    ws.onerror = (err) => {
      console.error('[WS] Error:', err);
    };

    ws.onmessage = (event) => {
      const msg = JSON.parse(event.data);
      handleServerEvent(msg);
    };

    wsRef.current = ws;
  }, []);

  const disconnect = useCallback(() => {
    clearTimeout(reconnectTimeout.current);
    wsRef.current?.close();
  }, []);

  useEffect(() => {
    connect();
    return disconnect;
  }, [connect, disconnect]);

  const handleServerEvent = useCallback((msg) => {
    const { type, data } = msg;

    switch (type) {
      case 'thinking':
        setIsThinking(true);
        setIsStreaming(false);
        break;

      case 'assistant_chunk':
        setIsThinking(false);
        setIsStreaming(true);
        setMessages(prev => {
          const last = prev[prev.length - 1];
          if (last && last.role === 'assistant' && last.streaming) {
            return [
              ...prev.slice(0, -1),
              { ...last, content: last.content + data.content },
            ];
          }
          return [
            ...prev,
            { role: 'assistant', content: data.content, streaming: true, id: Date.now() },
          ];
        });
        break;

      case 'assistant_done':
        setIsThinking(false);
        setIsStreaming(false);
        setMessages(prev => {
          const last = prev[prev.length - 1];
          if (last && last.role === 'assistant' && last.streaming) {
            return [...prev.slice(0, -1), { ...last, streaming: false }];
          }
          return prev;
        });
        break;

      case 'tool_call':
        setIsThinking(false);
        setMessages(prev => [
          ...prev,
          {
            role: 'tool_call',
            tool_name: data.tool_name,
            arguments: data.arguments,
            id: Date.now(),
          },
        ]);
        if (data.step) {
          setSteps(prev => [...prev, { ...data.step, status: 'running' }]);
        }
        break;

      case 'tool_result':
        setMessages(prev => [
          ...prev,
          {
            role: 'tool_result',
            tool_name: data.tool_name,
            result: data.result,
            is_error: data.is_error,
            old_content: data.old_content || null,
            new_content: data.new_content || null,
            id: Date.now(),
          },
        ]);
        if (data.step) {
          setSteps(prev =>
            prev.map(s =>
              s.step_number === data.step.step_number
                ? { ...s, status: data.step.status || 'done' }
                : s
            )
          );
        }
        break;

      case 'approval_request':
        setIsThinking(false);
        setApprovalRequest(data);
        break;

      case 'file_changed':
        setChangedFiles(prev => {
          if (prev.find(f => f.path === data.path)) return prev;
          return [...prev, { path: data.path, action: data.action }];
        });
        break;

      case 'sandbox_status':
        setSandboxStatus(data);
        // Auto-clear after 6 seconds
        setTimeout(() => setSandboxStatus(null), 6000);
        break;

      case 'file_tree_update':
        // Real-time file system change — notify App to refresh file tree
        if (onFileTreeUpdate) onFileTreeUpdate(data);
        break;

      case 'conversation_created':
        setConversationId(data.conversation_id);
        break;

      case 'error':
        setIsThinking(false);
        setIsStreaming(false);
        setMessages(prev => [
          ...prev,
          { role: 'error', content: data.content, id: Date.now() },
        ]);
        break;

      default:
        console.warn('[WS] Unknown event:', type);
    }
  }, []);

  const sendMessage = useCallback((content, workingDirectory) => {
    if (!wsRef.current || wsRef.current.readyState !== WebSocket.OPEN) return;

    // Add user message to local state immediately
    setMessages(prev => [
      ...prev,
      { role: 'user', content, id: Date.now() },
    ]);

    wsRef.current.send(JSON.stringify({
      type: 'user_message',
      data: {
        content,
        working_directory: workingDirectory,
        conversation_id: conversationId || '',
      },
    }));
  }, [conversationId]);

  const sendApproval = useCallback((approved) => {
    if (!wsRef.current || wsRef.current.readyState !== WebSocket.OPEN) return;
    wsRef.current.send(JSON.stringify({
      type: 'approval_response',
      data: { approved },
    }));
    setApprovalRequest(null);
  }, []);

  const cancelAgent = useCallback(() => {
    if (!wsRef.current || wsRef.current.readyState !== WebSocket.OPEN) return;
    wsRef.current.send(JSON.stringify({ type: 'cancel', data: {} }));
  }, []);

  const clearMessages = useCallback(() => {
    setMessages([]);
    setSteps([]);
    setChangedFiles([]);
    setConversationId(null);
  }, []);

  // Load a saved conversation into the current state
  const loadConversation = useCallback((conv) => {
    setConversationId(conv.id);
    setMessages(
      (conv.messages || []).map((m, i) => ({
        ...m,
        id: Date.now() + i,
      }))
    );
    setSteps([]);
    setChangedFiles([]);
  }, []);

  const sendSettings = useCallback((newSettings) => {
    if (!wsRef.current || wsRef.current.readyState !== WebSocket.OPEN) return;
    wsRef.current.send(JSON.stringify({
      type: 'settings_update',
      data: newSettings,
    }));
  }, []);

  return {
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
  };
}

