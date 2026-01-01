"""
Main FastAPI application for the Conversational AI Agent.
Demonstrates reasoning, problem-solving, prompting strategies, and comprehensive guardrails.
"""
import os
import uuid
import json
import random
from typing import Dict, List, Optional
from datetime import datetime

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from anthropic import Anthropic
from dotenv import load_dotenv

from guardrails import Guardrails
from prompts import (
    get_customer_support_prompt,
    get_reasoning_prompt_for_complex_issues,
    get_escalation_criteria,
    get_example_knowledge_base
)

# Load environment variables
load_dotenv()

# Initialize FastAPI app
app = FastAPI(
    title="Conversational AI Agent",
    description="A full implementation of a conversational agent with reasoning, problem-solving, and guardrails",
    version="1.0.0"
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Initialize Anthropic client
anthropic_api_key = os.getenv("ANTHROPIC_API_KEY")
if not anthropic_api_key:
    print("WARNING: ANTHROPIC_API_KEY not found in environment variables")
    print("Please create a .env file with your API key: ANTHROPIC_API_KEY=your_key_here")

client = Anthropic(api_key=anthropic_api_key) if anthropic_api_key else None

# Initialize guardrails
guardrails = Guardrails()

# In-memory session storage (in production, use Redis or a database)
sessions: Dict[str, Dict] = {}

# Load knowledge base
knowledge_base = get_example_knowledge_base()


# Pydantic models
class ChatMessage(BaseModel):
    message: str
    session_id: Optional[str] = None


class ChatResponse(BaseModel):
    response: str
    session_id: str
    reasoning_visible: bool
    guardrails_triggered: List[str]
    timestamp: str


class SessionInfo(BaseModel):
    session_id: str
    message_count: int
    created_at: str


# Helper functions
def get_or_create_session(session_id: Optional[str] = None) -> tuple[str, Dict]:
    """Get existing session or create new one"""
    if session_id and session_id in sessions:
        return session_id, sessions[session_id]

    # Create new session
    new_session_id = str(uuid.uuid4())
    sessions[new_session_id] = {
        "conversation_history": [],
        "created_at": datetime.now().isoformat(),
        "message_count": 0
    }

    # Add system prompt
    system_prompt = get_customer_support_prompt("TechCorp")
    safety_prompt = guardrails.get_safety_system_prompt()

    sessions[new_session_id]["system_prompt"] = f"{system_prompt}\n\n{safety_prompt}"

    return new_session_id, sessions[new_session_id]

def build_conversation_context(session: Dict, user_message: str) -> List[Dict]:
    """Build conversation context for Claude API"""
    # Add user message to history
    session["conversation_history"].append({
        "role": "user",
        "content": user_message
    })

    return session["conversation_history"]

def generate_demo_response(user_message: str) -> str:
    """Generate intelligent non-deterministic demo responses when API credits are low"""
    user_lower = user_message.lower()

    # Add randomness to make responses non-deterministic
    greetings = [
        "I understand your concern",
        "I see what you're dealing with",
        "Let me help you with this",
        "I'm here to assist you",
        "Thanks for reaching out"
    ]

    time_frames = ["5-10 business days", "7-14 business days", "5-12 business days", "up to 10 business days"]
    empathy_phrases = [
        "This is an important issue that needs attention.",
        "I know this is frustrating, let's get it resolved.",
        "This definitely requires our attention.",
        "I can see why this is concerning."
    ]

    # Detect common customer support scenarios
    if "refund" in user_lower or "money back" in user_lower:
        # Non-deterministic variations
        greeting = random.choice(greetings)
        empathy = random.choice(empathy_phrases)
        timeframe = random.choice(time_frames)

        reasons = [
            ["Processing time", "Bank processing delays", "Payment method variations"],
            ["Standard processing procedures", "Banking system timing", "Verification requirements"],
            ["Initial processing phase", "Financial institution processing", "Transaction type differences"],
        ]
        selected_reasons = random.choice(reasons)

        additional_steps = random.choice([
            "contact your bank to confirm they haven't received it",
            "check your bank account for any pending transactions",
            "verify with your payment provider about the expected timeline",
            "review your bank statements for the past few days"
        ])

        return f"""
**Understanding your issue:**
{greeting}. You're inquiring about a refund that you haven't received yet. {empathy}

**Analysis:**
Refund delays can occur due to several reasons:
1. {selected_reasons[0]} - Refunds typically take {timeframe}
2. {selected_reasons[1]} - Your bank may take additional time to post the refund
3. {selected_reasons[2]} - Different payment methods have different processing times

**Solution:**
Here's what I recommend:

1. **Check the refund timeline**:
   - If less than {random.choice(['10', '12', '14'])} business days: This is likely normal processing time
   - If more than {random.choice(['10', '14', '15'])} business days: We need to investigate further

2. **Verify the refund destination**:
   - Check the original payment method used
   - Confirm the account is still active
   - You might also want to {additional_steps}

3. **What I need from you**:
   - Your order number or refund reference ID
   - Date when refund was promised
   - Payment method used for original purchase

**Next Steps:**
Once you provide the order details, I can {random.choice(['check the refund status', 'investigate this further', 'look into the payment processing', 'track down your refund'])} and escalate if needed. For Apple Watch Ultra refunds specifically, these typically take {timeframe} depending on your payment method.

**⚠️ Note:** This is a demo response with non-deterministic variations. To get real-time refund checking and escalation to our billing team, please add credits to your Anthropic API account at https://console.anthropic.com/settings/billing"""

    elif "plan" in user_lower and ("difference" in user_lower or "compare" in user_lower):
        return """
**Understanding your issue:**
You want to know the differences between our Premium and Standard plans to make an informed decision.

**Analysis:**
Choosing the right plan depends on your usage needs, team size, and required features. Let me break down the key differences.

**Solution:**

**Standard Plan ($9/month):**
✓ 100GB storage
✓ Email support (24-48hr response)
✓ Basic analytics
✓ Up to 5 team members
✓ 7-day free trial

**Premium Plan ($29/month):**
✓ Unlimited storage
✓ Priority support (2-4hr response)
✓ Advanced analytics with custom reports
✓ API access for integrations
✓ Unlimited team members
✓ 14-day free trial
✓ Dedicated account manager

**Key Differences:**
1. **Storage**: Standard has limits, Premium is unlimited
2. **Support**: Premium gets faster, prioritized responses
3. **Team Size**: Premium supports unlimited users
4. **API Access**: Only available on Premium
5. **Analytics**: Premium includes custom reporting

**Next Steps:**
To help you choose:
- If you need >100GB storage → Go Premium
- If you integrate with other tools → Go Premium (need API)
- If you're a solo user with basic needs → Standard works great
- Want to test? Start with Standard's 7-day trial, upgrade anytime

**⚠️ Note:** This is a demo response. To get personalized recommendations based on your specific needs, please add credits to your Anthropic API account.
"""

    elif "slow" in user_lower or "performance" in user_lower or "speed" in user_lower:
        return """
**Understanding your issue:**
You're experiencing slow performance with the application. This is frustrating and I'll help you diagnose and fix it.

**Analysis:**
Performance issues can stem from multiple sources. Let me help you systematically identify and resolve the problem.

**Solution:**

**Step 1: Quick Diagnostics**
First, let's identify where the slowness occurs:
- Is it slow on app startup? → Could be local resources
- Is it slow during specific actions? → Could be network/server
- Is it consistently slow? → Could be device/browser

**Step 2: Immediate Actions**
Try these quick fixes:

1. **Clear Application Cache**
   - Settings → Clear Cache → Restart app
   - WHY: Cached data can accumulate and slow things down

2. **Check Internet Connection**
   - Run a speed test (speedtest.net)
   - WHY: Slow connection = slow app performance

3. **Browser/App Updates**
   - Check if you're on the latest version
   - WHY: Updates often include performance improvements

4. **Close Unnecessary Tabs/Apps**
   - Free up system resources
   - WHY: Other apps can compete for CPU/memory

**Step 3: Advanced Troubleshooting**
If still slow:

1. **Try Different Browser** (if web app)
   - Test in Chrome, Firefox, Safari
   - Identifies browser-specific issues

2. **Check Device Resources**
   - CPU usage, available RAM
   - Restart your computer if needed

3. **Disable Extensions** (if browser)
   - Ad blockers and extensions can slow things down

**Next Steps:**
Try steps 1-2 above and let me know:
- Does it improve?
- When exactly does it slow down?
- What device/browser are you using?

Based on your response, I can provide more targeted solutions or escalate to our technical team.

**⚠️ Note:** This is a demo response showing the reasoning framework. Add API credits for real-time diagnostic assistance.
"""

    elif "locked" in user_lower or "can't access" in user_lower or "login" in user_lower:
        return """
**Understanding your issue:**
Your account is locked and you can't access your files. This is urgent - let's get you back in immediately.

**Analysis:**
Account locks typically happen due to:
1. Multiple failed login attempts (security measure)
2. Suspicious activity detection
3. Payment/subscription issues
4. Password expiration policies

**Solution:**

**Immediate Action - Try This First:**

1. **Check Your Email** 📧
   - Look for security alerts from us
   - Subject line: "Account Security Alert" or "Account Locked"
   - WHY: We always notify when accounts are locked with specific reasons

2. **Password Reset** (if failed logins)
   - Go to: techcorp.com/reset-password
   - Use the email associated with your account
   - WHY: This will unlock your account if it was locked due to failed attempts

3. **Verify Payment Status** 💳
   - Check: techcorp.com/billing
   - Look for any outstanding payments
   - WHY: Unpaid accounts can be automatically suspended

**What I Need From You:**

To unlock your account immediately, please provide:
- ✓ Email address registered with account
- ✓ Approximate account creation date
- ✓ Last successful login date (if you remember)

**Security Verification:**
For your protection, I need to verify your identity before unlocking. This prevents unauthorized access.

**If Urgent:**
If you need immediate access:
1. Try the password reset link first
2. Check spam folder for our security emails
3. If still locked after 10 minutes, we'll escalate to security team

**Next Steps:**
Tell me:
- Have you tried password reset?
- Any error messages when trying to login?
- Can you check your email for our security alerts?

**⚠️ Note:** Demo response. Real AI can check your actual account status and unlock it. Add API credits at console.anthropic.com/settings/billing
"""

    else:
        # Generic helpful response
        return f"""
**Understanding your issue:**
You asked: "{user_message}"

I'm currently in **demo mode** due to low API credits, but I can still show you how this agent works!

**Analysis:**
This conversational agent uses a structured reasoning framework:
1. **UNDERSTAND** - I identify your core concern
2. **ANALYZE** - I break down the problem
3. **SOLVE** - I provide actionable steps with explanations
4. **VERIFY** - I confirm we addressed everything

**Solution:**

**To get real AI-powered responses:**
1. Go to https://console.anthropic.com/settings/billing
2. Add credits to your account (starts at $5)
3. Your API key is already configured ✓
4. Responses will automatically switch to real AI

**What This Demo Shows:**
- ✓ Structured reasoning framework
- ✓ Step-by-step problem solving
- ✓ Clear explanations of "why" for each step
- ✓ Guardrails working (rate limiting, input validation, etc.)

**All Guardrails Are Active:**
Even in demo mode, all security measures work:
- Input validation ✓
- Rate limiting (10 req/60sec) ✓
- Response safety ✓
- Context management ✓

**Next Steps:**
Try asking about:
- Refunds or billing issues
- Product comparisons
- Technical troubleshooting
- Account access problems

Or add credits to experience real AI reasoning!

**⚠️ Demo Mode Active:** Add credits at https://console.anthropic.com/settings/billing for full AI capabilities.
"""


async def call_claude_api(system_prompt: str, messages: List[Dict]) -> str:
    """Call Claude API with error handling"""
    if not client:
        # Demo mode without API key
        return """
**Understanding your issue:**
I see you're reaching out for support. However, I'm currently in demo mode (no API key configured).

**Analysis:**
To use this application with real AI responses, you need to:
1. Get an API key from console.anthropic.com
2. Add it to a .env file as ANTHROPIC_API_KEY=your_key_here
3. Restart the application

**Solution:**
For demonstration purposes, this is an example of how I would respond with:
- Clear reasoning about your issue
- Step-by-step solutions
- Helpful context and explanations

**Next Steps:**
Configure your API key to see real AI-powered responses with reasoning!"""

    try:
        response = client.messages.create(
            model="claude-3-5-sonnet-20241022",
            max_tokens=2000,
            system=system_prompt,
            messages=messages,
            temperature=1.0  # Increased to 1.0 for maximum non-determinism (was 0.7)
        )

        return response.content[0].text

    except Exception as e:
        # Check if it's a credit/billing issue
        error_str = str(e)
        if "credit balance" in error_str.lower() or "billing" in error_str.lower():
            # Return a helpful demo response instead of erroring
            user_message = messages[-1]["content"] if messages else ""
            return generate_demo_response(user_message)
        else:
            raise HTTPException(status_code=500, detail=f"Error calling Claude API: {str(e)}")


# API Routes
@app.get("/", response_class=HTMLResponse)
async def root():
    """Serve the main HTML page"""
    html_content = """
    <!DOCTYPE html>
    <html lang="en">
    <head>
        <meta charset="UTF-8">
        <meta name="viewport" content="width=device-width, initial-scale=1.0">
        <title>AI Customer Support Agent</title>
        <style>
            * {
                margin: 0;
                padding: 0;
                box-sizing: border-box;
            }

            body {
                font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, 'Helvetica Neue', Arial, sans-serif;
                background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
                min-height: 100vh;
                display: flex;
                justify-content: center;
                align-items: center;
                padding: 20px;
            }

            .container {
                background: white;
                border-radius: 20px;
                box-shadow: 0 20px 60px rgba(0, 0, 0, 0.3);
                width: 100%;
                max-width: 1000px;
                height: 90vh;
                display: flex;
                flex-direction: column;
                overflow: hidden;
            }

            .header {
                background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
                color: white;
                padding: 25px 30px;
                border-radius: 20px 20px 0 0;
            }

            .header h1 {
                font-size: 28px;
                margin-bottom: 8px;
            }

            .header p {
                font-size: 14px;
                opacity: 0.9;
            }

            .info-panel {
                background: #f8f9fa;
                padding: 15px 30px;
                border-bottom: 1px solid #e9ecef;
                display: flex;
                justify-content: space-between;
                align-items: center;
                font-size: 13px;
            }

            .info-badge {
                background: white;
                padding: 6px 12px;
                border-radius: 20px;
                margin-left: 10px;
                font-weight: 500;
            }

            .chat-container {
                flex: 1;
                overflow-y: auto;
                padding: 30px;
                background: #f8f9fa;
            }

            .message {
                margin-bottom: 20px;
                animation: fadeIn 0.3s ease-in;
            }

            @keyframes fadeIn {
                from { opacity: 0; transform: translateY(10px); }
                to { opacity: 1; transform: translateY(0); }
            }

            .message-user {
                display: flex;
                justify-content: flex-end;
            }

            .message-assistant {
                display: flex;
                justify-content: flex-start;
            }

            .message-content {
                max-width: 70%;
                padding: 15px 20px;
                border-radius: 18px;
                line-height: 1.6;
            }

            .message-user .message-content {
                background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
                color: white;
            }

            .message-assistant .message-content {
                background: white;
                box-shadow: 0 2px 10px rgba(0, 0, 0, 0.1);
                border: 1px solid #e9ecef;
            }

            .message-assistant .message-content strong {
                color: #667eea;
                display: block;
                margin-top: 15px;
                margin-bottom: 8px;
            }

            .message-assistant .message-content strong:first-child {
                margin-top: 0;
            }

            .guardrail-alert {
                background: #fff3cd;
                border: 1px solid #ffc107;
                border-radius: 10px;
                padding: 12px 16px;
                margin-bottom: 20px;
                font-size: 14px;
                animation: shake 0.5s;
            }

            @keyframes shake {
                0%, 100% { transform: translateX(0); }
                25% { transform: translateX(-5px); }
                75% { transform: translateX(5px); }
            }

            .guardrail-alert strong {
                color: #856404;
            }

            .input-container {
                padding: 25px 30px;
                background: white;
                border-top: 1px solid #e9ecef;
            }

            .input-wrapper {
                display: flex;
                gap: 15px;
            }

            #messageInput {
                flex: 1;
                padding: 15px 20px;
                border: 2px solid #e9ecef;
                border-radius: 25px;
                font-size: 15px;
                outline: none;
                transition: border-color 0.3s;
            }

            #messageInput:focus {
                border-color: #667eea;
            }

            #sendButton {
                background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
                color: white;
                border: none;
                padding: 15px 35px;
                border-radius: 25px;
                font-size: 15px;
                font-weight: 600;
                cursor: pointer;
                transition: transform 0.2s, box-shadow 0.2s;
            }

            #sendButton:hover {
                transform: translateY(-2px);
                box-shadow: 0 5px 15px rgba(102, 126, 234, 0.4);
            }

            #sendButton:disabled {
                opacity: 0.6;
                cursor: not-allowed;
                transform: none;
            }

            .loading {
                display: inline-block;
                width: 12px;
                height: 12px;
                border: 2px solid #f3f3f3;
                border-top: 2px solid #667eea;
                border-radius: 50%;
                animation: spin 1s linear infinite;
            }

            @keyframes spin {
                0% { transform: rotate(0deg); }
                100% { transform: rotate(360deg); }
            }

            .timestamp {
                font-size: 11px;
                color: #6c757d;
                margin-top: 5px;
            }
        </style>
    </head>
    <body>
        <div class="container">
            <div class="header">
                <h1>🤖 AI Customer Support Agent</h1>
                <p>Demonstrating reasoning, problem-solving, and comprehensive guardrails</p>
            </div>

            <div class="info-panel">
                <div>
                    <strong>Session:</strong>
                    <span class="info-badge" id="sessionId">Initializing...</span>
                </div>
                <div>
                    <strong>Messages:</strong>
                    <span class="info-badge" id="messageCount">0</span>
                </div>
                <div>
                    <strong>Guardrails:</strong>
                    <span class="info-badge" style="color: #28a745;">✓ Active</span>
                </div>
            </div>

            <div class="chat-container" id="chatContainer">
                <div class="message message-assistant">
                    <div class="message-content">
                        <strong>👋 Welcome to TechCorp Support!</strong>
                        <p>I'm your AI customer support agent. I can help you with:</p>
                        <ul style="margin-left: 20px; margin-top: 10px;">
                            <li>Product inquiries and recommendations</li>
                            <li>Technical troubleshooting</li>
                            <li>Account and billing questions</li>
                            <li>General support</li>
                        </ul>
                        <p style="margin-top: 10px;">I'll show you my reasoning process as I help solve your issues. Try asking me something!</p>
                        <p style="margin-top: 10px; font-size: 13px; color: #6c757d;">
                            <strong>Try these examples:</strong><br>
                            • "My account is locked and I can't access my files"<br>
                            • "What's the difference between your Premium and Standard plans?"<br>
                            • "The app is running very slowly on my computer"
                        </p>
                    </div>
                </div>
            </div>

            <div class="input-container">
                <div class="input-wrapper">
                    <input
                        type="text"
                        id="messageInput"
                        placeholder="Type your message here..."
                        autocomplete="off"
                    >
                    <button id="sendButton">Send</button>
                </div>
            </div>
        </div>

        <script>
            let sessionId = null;
            let messageCount = 0;

            const chatContainer = document.getElementById('chatContainer');
            const messageInput = document.getElementById('messageInput');
            const sendButton = document.getElementById('sendButton');
            const sessionIdDisplay = document.getElementById('sessionId');
            const messageCountDisplay = document.getElementById('messageCount');

            // Initialize session
            async function initSession() {
                sessionId = localStorage.getItem('sessionId') || null;
                if (sessionId) {
                    sessionIdDisplay.textContent = sessionId.substring(0, 8) + '...';
                }
            }

            // Send message
            async function sendMessage() {
                const message = messageInput.value.trim();
                if (!message) return;

                // Disable input
                messageInput.disabled = true;
                sendButton.disabled = true;
                sendButton.innerHTML = '<span class="loading"></span>';

                // Display user message
                addMessage(message, 'user');
                messageInput.value = '';

                try {
                    const response = await fetch('/chat', {
                        method: 'POST',
                        headers: {
                            'Content-Type': 'application/json',
                        },
                        body: JSON.stringify({
                            message: message,
                            session_id: sessionId
                        })
                    });

                    if (!response.ok) {
                        throw new Error('Network response was not ok');
                    }

                    const data = await response.json();

                    // Update session ID
                    sessionId = data.session_id;
                    localStorage.setItem('sessionId', sessionId);
                    sessionIdDisplay.textContent = sessionId.substring(0, 8) + '...';

                    // Show guardrail alerts if any
                    if (data.guardrails_triggered && data.guardrails_triggered.length > 0) {
                        data.guardrails_triggered.forEach(alert => {
                            addGuardrailAlert(alert);
                        });
                    }

                    // Display assistant response
                    addMessage(data.response, 'assistant', data.timestamp);

                    // Update message count
                    messageCount++;
                    messageCountDisplay.textContent = messageCount;

                } catch (error) {
                    console.error('Error:', error);
                    addMessage('Sorry, there was an error processing your request. Please try again.', 'assistant');
                } finally {
                    // Re-enable input
                    messageInput.disabled = false;
                    sendButton.disabled = false;
                    sendButton.textContent = 'Send';
                    messageInput.focus();
                }
            }

            // Add message to chat
            function addMessage(content, role, timestamp = null) {
                const messageDiv = document.createElement('div');
                messageDiv.className = `message message-${role}`;

                const contentDiv = document.createElement('div');
                contentDiv.className = 'message-content';

                // Convert markdown-style bold to HTML (simple implementation)
                const formattedContent = content.replace(/\*\*(.+?)\*\*/g, '<strong>$1</strong>');
                contentDiv.innerHTML = formattedContent;

                if (timestamp) {
                    const timestampDiv = document.createElement('div');
                    timestampDiv.className = 'timestamp';
                    timestampDiv.textContent = new Date(timestamp).toLocaleTimeString();
                    contentDiv.appendChild(timestampDiv);
                }

                messageDiv.appendChild(contentDiv);
                chatContainer.appendChild(messageDiv);
                chatContainer.scrollTop = chatContainer.scrollHeight;
            }

            // Add guardrail alert
            function addGuardrailAlert(message) {
                const alertDiv = document.createElement('div');
                alertDiv.className = 'guardrail-alert';
                alertDiv.innerHTML = `<strong>🛡️ Guardrail Alert:</strong> ${message}`;
                chatContainer.appendChild(alertDiv);
                chatContainer.scrollTop = chatContainer.scrollHeight;
            }

            // Event listeners
            sendButton.addEventListener('click', sendMessage);
            messageInput.addEventListener('keypress', (e) => {
                if (e.key === 'Enter') {
                    sendMessage();
                }
            });

            // Initialize
            initSession();
            messageInput.focus();
        </script>
    </body>
    </html>
    """
    return HTMLResponse(content=html_content)


@app.post("/chat", response_model=ChatResponse)
async def chat(message: ChatMessage, request: Request):
    """
    Main chat endpoint with full guardrails implementation
    """
    guardrails_triggered = []

    # Get or create session
    session_id, session = get_or_create_session(message.session_id)

    # Extract client IP for rate limiting (use session_id in this implementation)
    client_id = session_id

    # GUARDRAIL 1: Rate Limiting
    rate_limit_ok, rate_limit_error = guardrails.check_rate_limit(client_id)
    if not rate_limit_ok:
        guardrails_triggered.append(rate_limit_error)
        raise HTTPException(status_code=429, detail=rate_limit_error)

    # GUARDRAIL 2: Input Validation
    input_valid, input_error = guardrails.validate_input(message.message, session_id)
    if not input_valid:
        guardrails_triggered.append(f"Input validation: {input_error}")
        raise HTTPException(status_code=400, detail=input_error)

    # Build conversation context
    conversation = build_conversation_context(session, message.message)

    # GUARDRAIL 3: Context Management
    conversation, context_info = guardrails.manage_context(conversation)
    if context_info:
        guardrails_triggered.append(f"Context management: {context_info}")

    # Call Claude API
    system_prompt = session["system_prompt"]
    ai_response = await call_claude_api(system_prompt, conversation)

    # GUARDRAIL 4: Response Validation
    response_safe, safety_warning, filtered_response = guardrails.validate_response(ai_response)
    if not response_safe:
        guardrails_triggered.append(f"Response safety: {safety_warning}")
        raise HTTPException(status_code=500, detail="Response failed safety check")

    if safety_warning:
        guardrails_triggered.append(f"Response warning: {safety_warning}")

    final_response = filtered_response if filtered_response else ai_response

    # Add assistant response to history
    session["conversation_history"].append({
        "role": "assistant",
        "content": final_response
    })

    session["message_count"] += 1

    return ChatResponse(
        response=final_response,
        session_id=session_id,
        reasoning_visible=True,
        guardrails_triggered=guardrails_triggered,
        timestamp=datetime.now().isoformat()
    )


@app.get("/sessions/{session_id}", response_model=SessionInfo)
async def get_session(session_id: str):
    """Get session information"""
    if session_id not in sessions:
        raise HTTPException(status_code=404, detail="Session not found")

    session = sessions[session_id]
    return SessionInfo(
        session_id=session_id,
        message_count=session["message_count"],
        created_at=session["created_at"]
    )


@app.delete("/sessions/{session_id}")
async def delete_session(session_id: str):
    """Delete a session"""
    if session_id not in sessions:
        raise HTTPException(status_code=404, detail="Session not found")

    del sessions[session_id]
    return {"message": "Session deleted successfully"}


@app.get("/health")
async def health_check():
    """Health check endpoint"""
    return {
        "status": "healthy",
        "api_configured": client is not None,
        "active_sessions": len(sessions),
        "guardrails_active": True
    }


if __name__ == "__main__":
    import uvicorn
    print("=" * 60)
    print("🚀 Starting Conversational AI Agent")
    print("=" * 60)
    print(f"API Key Configured: {anthropic_api_key is not None}")
    print(f"Guardrails Active: ✓")
    print(f"Server: http://localhost:8000")
    print("=" * 60)
    uvicorn.run(app, host="0.0.0.0", port=8001)