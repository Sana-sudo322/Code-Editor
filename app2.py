import streamlit as st
import sys
from io import StringIO
import traceback
import time
import contextlib
import os

# Page configuration
st.set_page_config(
    page_title="AI-Powered Code Executor IDE",
    page_icon="🤖",
    layout="wide"
)

# Custom CSS for IDE-like appearance
st.markdown("""
    <style>
    .stTextArea textarea {
        font-family: 'Courier New', monospace;
        font-size: 14px;
    }
    .console-output {
        background-color: #1e1e1e;
        color: #d4d4d4;
        padding: 15px;
        border-radius: 5px;
        font-family: 'Courier New', monospace;
        font-size: 14px;
        white-space: pre-wrap;
        max-height: 400px;
        overflow-y: auto;
    }
    .error-output {
        color: #f48771;
    }
    .success-output {
        color: #4ec9b0;
    }
    .ai-fixing {
        color: #ffd700;
    }
    .fix-attempt {
        background-color: #2d2d30;
        border-left: 3px solid #007acc;
        padding: 10px;
        margin: 10px 0;
        border-radius: 3px;
    }
    </style>
""", unsafe_allow_html=True)

# Initialize session state
if 'code_history' not in st.session_state:
    st.session_state.code_history = []
if 'output_history' not in st.session_state:
    st.session_state.output_history = []
if 'ai_enabled' not in st.session_state:
    st.session_state.ai_enabled = False
if 'api_key' not in st.session_state:
    st.session_state.api_key = ''
if 'fix_attempts' not in st.session_state:
    st.session_state.fix_attempts = []
if 'fixed_code' not in st.session_state:
    st.session_state.fixed_code = None
if 'current_code' not in st.session_state:
    st.session_state.current_code = '# Write your Python code here\nprint("Hello from AI-Powered IDE!")'

def execute_code(code, language="python"):
    """
    Execute code and capture output, errors, and execution time
    """
    output = StringIO()
    error_output = StringIO()
    result = {
        'stdout': '',
        'stderr': '',
        'execution_time': 0,
        'success': True,
        'error_line': None,
        'error_type': None
    }
    
    start_time = time.time()
    
    try:
        if language == "python":
            # Redirect stdout and stderr
            with contextlib.redirect_stdout(output), contextlib.redirect_stderr(error_output):
                # Create a namespace for execution
                namespace = {}
                # Execute the code
                exec(code, namespace)
            
            result['stdout'] = output.getvalue()
            result['stderr'] = error_output.getvalue()
            
    except Exception as e:
        result['success'] = False
        result['stderr'] = traceback.format_exc()
        
        # Extract error information
        tb = sys.exc_info()[2]
        if tb:
            result['error_line'] = tb.tb_lineno
        result['error_type'] = type(e).__name__
    
    result['execution_time'] = time.time() - start_time
    
    return result

def fix_code_with_ai(code, error_message, api_key, max_attempts=3):
    """
    Use Gemini AI to fix the code based on the error message
    """
    import google.generativeai as genai
    
    # Configure Gemini
    genai.configure(api_key=api_key)
    
    # Use the latest Gemini model
    model = genai.GenerativeModel('gemini-2.5-flash')
    
    attempts = []
    current_code = code
    
    for attempt in range(max_attempts):
        try:
            # First, execute current code to see if it works
            result = execute_code(current_code)
            
            if result['success']:
                return {
                    'success': True,
                    'fixed_code': current_code,
                    'attempts': attempts,
                    'total_attempts': attempt + 1
                }
            
            # If failed, ask AI to fix it
            prompt = f"""You are a Python debugging expert. Fix the following code that has an error.

Original Code:
```python
{current_code}
```

Error Message:
```
{result['stderr']}
```

Please provide ONLY the fixed Python code without any explanations, markdown formatting, or code block markers. Just the raw Python code that will execute successfully."""

            # Generate response from Gemini
            response = model.generate_content(prompt)
            
            # Extract the fixed code from response
            fixed_code = response.text.strip()
            
            # Remove code block markers if present
            if fixed_code.startswith("```python"):
                fixed_code = fixed_code.split("```python")[1]
            if fixed_code.startswith("```"):
                fixed_code = fixed_code.split("```")[1]
            if fixed_code.endswith("```"):
                fixed_code = fixed_code.rsplit("```", 1)[0]
            
            fixed_code = fixed_code.strip()
            
            # Record this attempt
            attempts.append({
                'attempt_number': attempt + 1,
                'error': result['stderr'],
                'proposed_fix': fixed_code
            })
            
            current_code = fixed_code
            
        except Exception as e:
            return {
                'success': False,
                'error': f"AI Error: {str(e)}",
                'attempts': attempts
            }
    
    # If we exhausted all attempts
    return {
        'success': False,
        'error': "Max attempts reached without success",
        'attempts': attempts
    }

# Title and description
st.title("🤖 AI-Powered Code Executor IDE")
st.markdown("Write code and let AI automatically fix errors!")

# Sidebar for settings
with st.sidebar:
    st.header("⚙️ Settings")
    
    # AI Agent Configuration
    st.subheader("🤖 AI Agent (Gemini)")
    
    ai_enabled = st.toggle("Enable AI Auto-Fix", value=st.session_state.ai_enabled)
    st.session_state.ai_enabled = ai_enabled
    
    if ai_enabled:
        api_key = st.text_input(
            "Google Gemini API Key",
            type="password",
            value=st.session_state.api_key,
            help="Enter your Google Gemini API key to enable AI fixing"
        )
        st.session_state.api_key = api_key
        
        if not api_key:
            st.warning("⚠️ Please enter your API key to use AI auto-fix")
            st.markdown("[Get API Key](https://makersuite.google.com/app/apikey)")
        else:
            st.success("✅ AI Agent Ready (Gemini)")
        
        max_fix_attempts = st.slider("Max Fix Attempts", 1, 5, 3)
    else:
        max_fix_attempts = 3
    
    st.divider()
    
    language = st.selectbox(
        "Language",
        ["python", "javascript (coming soon)"],
        disabled=False
    )
    
    st.divider()
    
    st.header("📝 Code Templates")
    if st.button("Hello World"):
        st.session_state.current_code = 'print("Hello, World!")'
        st.rerun()
    
    if st.button("Loop Example"):
        st.session_state.current_code = '''for i in range(5):
    print(f"Count: {i}")'''
        st.rerun()
    
    if st.button("Function Example"):
        st.session_state.current_code = '''def greet(name):
    return f"Hello, {name}!"

print(greet("User"))'''
        st.rerun()
    
    if st.button("Buggy Code (Test AI)"):
        st.session_state.current_code = '''# Code with intentional errors
x = 10
y = 0
result = x / y  # Division by zero
print(result)'''
        st.rerun()
    
    st.divider()
    
    if st.button("Clear All", type="secondary"):
        st.session_state.code_history = []
        st.session_state.output_history = []
        st.session_state.fix_attempts = []
        st.session_state.fixed_code = None
        st.rerun()

# Main layout
col1, col2 = st.columns([1, 1])

with col1:
    st.subheader("📄 Code Editor")
    
    code_input = st.text_area(
        "Write your code:",
        value=st.session_state.current_code,
        height=400,
        key="code_editor",
        help="Write Python code and click 'Run Code' to execute"
    )
    
    # Update current code in session state
    st.session_state.current_code = code_input
    
    col_btn1, col_btn2, col_btn3 = st.columns([1, 1, 1])
    
    with col_btn1:
        run_button = st.button("▶️ Run Code", type="primary", use_container_width=True)
    
    with col_btn2:
        clear_button = st.button("🗑️ Clear Code", use_container_width=True)
    
    with col_btn3:
        save_button = st.button("💾 Save Snippet", use_container_width=True)

with col2:
    st.subheader("🖥️ Console Output")
    
    # Execute code when button is clicked
    if run_button and code_input.strip():
        # First, try to execute the original code
        with st.spinner("Executing code..."):
            result = execute_code(code_input, language.split()[0])
            
            # If code fails and AI is enabled, try to fix it
            if not result['success'] and st.session_state.ai_enabled and st.session_state.api_key:
                st.markdown("""
                    <div class="console-output">
                        <span class="error-output">✗ Initial execution failed</span><br>
                        <span class="ai-fixing">🤖 Gemini AI is analyzing and fixing the error...</span>
                    </div>
                """, unsafe_allow_html=True)
                
                # Show original error
                with st.expander("❌ Original Error", expanded=False):
                    st.code(result['stderr'], language="python")
                
                # Use AI to fix the code
                fix_result = fix_code_with_ai(
                    code_input, 
                    result['stderr'], 
                    st.session_state.api_key,
                    max_fix_attempts
                )
                
                st.session_state.fix_attempts = fix_result.get('attempts', [])
                
                if fix_result['success']:
                    st.success(f"✨ Gemini AI fixed the code in {fix_result['total_attempts']} attempt(s)!")
                    
                    # Store the fixed code
                    st.session_state.fixed_code = fix_result['fixed_code']
                    
                    # Show the fixing process
                    with st.expander("🔧 AI Fixing Process", expanded=True):
                        for attempt in fix_result['attempts']:
                            st.markdown(f"**Attempt {attempt['attempt_number']}:**")
                            st.code(attempt['proposed_fix'], language="python")
                    
                    # Execute the fixed code
                    fixed_result = execute_code(fix_result['fixed_code'])
                    
                    st.markdown(f"""
                        <div class="console-output">
                            <span class="success-output">✓ Fixed code executed successfully ({fixed_result['execution_time']:.4f}s)</span><br><br>
                            {fixed_result['stdout'] if fixed_result['stdout'] else '<span style="color: #888;">No output</span>'}
                        </div>
                    """, unsafe_allow_html=True)
                    
                    # Add button to copy fixed code to editor
                    if st.button("📋 Copy Fixed Code to Editor", type="primary", use_container_width=True):
                        st.session_state.current_code = st.session_state.fixed_code
                        st.success("✅ Fixed code copied to editor!")
                        st.rerun()
                    
                    # Store in history
                    st.session_state.code_history.append(fix_result['fixed_code'])
                    st.session_state.output_history.append(fixed_result)
                else:
                    st.error(f"❌ Gemini AI couldn't fix the code: {fix_result.get('error', 'Unknown error')}")
                    
                    # Show attempts
                    if fix_result.get('attempts'):
                        with st.expander("🔧 AI Fix Attempts", expanded=True):
                            for attempt in fix_result['attempts']:
                                st.markdown(f"**Attempt {attempt['attempt_number']}:**")
                                st.code(attempt['proposed_fix'], language="python")
                                st.error(f"Error: {attempt['error'][:200]}...")
                    
                    # Show original error
                    st.markdown(f"""
                        <div class="console-output">
                            <span class="error-output">✗ Original execution failed ({result['execution_time']:.4f}s)</span><br><br>
                            <span class="error-output">{result['stderr']}</span>
                        </div>
                    """, unsafe_allow_html=True)
            
            elif not result['success']:
                # No AI enabled, just show error
                st.session_state.code_history.append(code_input)
                st.session_state.output_history.append(result)
                
                st.markdown(f"""
                    <div class="console-output">
                        <span class="error-output">✗ Execution failed ({result['execution_time']:.4f}s)</span><br><br>
                        <span class="error-output">{result['stderr']}</span>
                    </div>
                """, unsafe_allow_html=True)
                
                if not st.session_state.ai_enabled:
                    st.info("💡 Enable AI Auto-Fix in the sidebar to automatically fix errors!")
            
            else:
                # Success on first try
                st.session_state.code_history.append(code_input)
                st.session_state.output_history.append(result)
                
                st.markdown(f"""
                    <div class="console-output">
                        <span class="success-output">✓ Execution successful ({result['execution_time']:.4f}s)</span><br><br>
                        {result['stdout'] if result['stdout'] else '<span style="color: #888;">No output</span>'}
                    </div>
                """, unsafe_allow_html=True)
                
                if result['stderr']:
                    st.warning("Warnings:\n" + result['stderr'])
    
    elif run_button:
        st.warning("Please write some code before running!")
    
    # Display last output if exists
    elif st.session_state.output_history:
        last_result = st.session_state.output_history[-1]
        if last_result['success']:
            st.markdown(f"""
                <div class="console-output">
                    <span class="success-output">✓ Last execution ({last_result['execution_time']:.4f}s)</span><br><br>
                    {last_result['stdout'] if last_result['stdout'] else '<span style="color: #888;">No output</span>'}
                </div>
            """, unsafe_allow_html=True)
        else:
            st.markdown(f"""
                <div class="console-output">
                    <span class="error-output">✗ Last execution failed ({last_result['execution_time']:.4f}s)</span><br><br>
                    <span class="error-output">{last_result['stderr']}</span>
                </div>
            """, unsafe_allow_html=True)

# Handle clear button
if clear_button:
    st.session_state.current_code = "# Write your Python code here\n"
    st.session_state.fixed_code = None
    st.rerun()

# Handle save button
if save_button and code_input.strip():
    st.success("Code snippet saved to history!")
    st.session_state.code_history.append(code_input)

# Execution History
if st.session_state.code_history:
    st.divider()
    st.subheader("📚 Execution History")
    
    with st.expander(f"View {len(st.session_state.code_history)} previous executions"):
        for idx, (code, output) in enumerate(zip(
            reversed(st.session_state.code_history[-5:]),
            reversed(st.session_state.output_history[-5:])
        )):
            st.markdown(f"**Execution #{len(st.session_state.code_history) - idx}**")
            st.code(code, language="python")
            if output['success']:
                st.success(f"Output: {output['stdout'][:100]}...")
            else:
                st.error(f"Error: {output['stderr'][:100]}...")
            st.divider()

# Footer
st.markdown("---")
st.markdown("Built with ❤️ using Streamlit & Gemini AI | AI-Powered Code Fixing")