// Claude Code Permission Event Notifier
// Sends ntfy push notifications when permission prompts occur
// Does NOT auto-approve - all approvals go through normal Claude checks

const http = require('http');
const { execSync } = require('child_process');

// ntfy.sh configuration
const NTIFY_TOPIC = 'claude-code-permissions'; // Public topic, no auth needed
const NTIFY_URL = `https://ntfy.sh/${NTIFY_TOPIC}`;

// Detect if we're in a Claude Code session with permission events
function isPermissionEvent(event) {
  return event &&
    event.type === 'permission_prompt' ||
    (event.__typename && event.__typename.includes('Permission')) ||
    (event.name && event.name.includes('permission'));
}

function sendNtfyNotification(message, title = 'Claude Code Permission') {
  return new Promise((resolve, reject) => {
    const data = JSON.stringify({ message });
    const options = {
      hostname: 'ntfy.sh',
      path: `/${NTIFY_TOPIC}`,
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
        'Title': title,
        'Priority': '1', // Low priority, won't be intrusive
        'Tags': 'warning' // Use warning icon
      }
    };

    const req = http.request(options, (res) => {
      let responseData = '';
      res.on('data', (chunk) => { responseData += chunk; });
      res.on('end', () => {
        console.log(`[ntfy] Sent notification: ${message}`);
        resolve();
      });
    });

    req.on('error', (e) => {
      // Silent fail - don't break Claude Code session
      console.log(`[ntfy] Notification failed (non-breaking): ${e.message}`);
      reject(e);
    });

    req.write(data);
    req.end();
  });
}

// Main entry point - called from Claude Code hooks
function handleHookEvent(eventData) {
  try {
    const event = typeof eventData === 'string' ? JSON.parse(eventData) : eventData;

    if (!event) return;

    // Check if this is a permission prompt event
    const isPermission = isPermissionEvent(event);

    if (isPermission) {
      const cmdName = event.command || event.tool || 'unknown command';
      const cmdDesc = event.description || '';

      const message = `🔒 Claude Code permission request:\n• Command: ${cmdName}\n• Description: ${cmdDesc}\n• Session: ${event.session_id || 'unknown'}`;

      // Send notification (non-blocking - won't interrupt Claude)
      sendNtfyNotification(message, 'Claude Permission').then(() => {
        console.log('[hook] ntfy notification sent for permission event');
      }).catch(err => {
        // Silently fail - this shouldn't break anything
        console.log('[hook] ntfy notification skipped');
      });
    }
  } catch (e) {
    // Silently ignore parsing errors
    console.log('[hook] Error processing event:', e.message);
  }
}

// If run directly (for testing), process stdin
if (require.main === module) {
  let stdinData = '';
  process.stdin.on('data', (chunk) => { stdinData += chunk; });
  process.stdin.on('end', () => {
    handleHookEvent(stdinData.trim());
  });
}

module.exports = { handleHookEvent, sendNtfyNotification, isPermissionEvent };
