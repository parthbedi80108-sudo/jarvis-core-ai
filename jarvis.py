import ollama
import time
import os
import webbrowser
import platform
import sys
import subprocess

if platform.system() == "Windows":
    try:
        sys.stdout.reconfigure(encoding='utf-8')
    except AttributeError:
        pass

def execute_stark_action(command_text):
    text = command_text.lower().strip()
    
    try:
        # 1. Command Prompt / Terminal
        if "cmd" in text or "command prompt" in text:
            os.system("start cmd")
            return "Command Prompt initialized, Sir."
            
        # 2. File Explorer
        elif text in ["file explorer", "this pc", "folder", "explorer"]:
            os.system("start explorer")
            return "File Explorer open, Sir."

        # 3. Windows Settings
        elif "settings" in text:
            os.system("start ms-settings:")
            return "Accessing system configuration settings, Sir."
            
        # 4. Foolproof Start Menu & App Launcher
        elif text.startswith("open "):
            app_name = text.replace("open ", "").strip()
            
            # Common shortcuts mapping
            app_map = {
                "notepad": "notepad",
                "calc": "calc",
                "calculator": "calc",
                "vscode": "code",
                "code": "code",
                "chrome": "start chrome",
                "spotify": "start spotify:",
                "whatsapp": "start whatsapp:",
                "settings": "start ms-settings:",
                "cmd": "start cmd",
                "terminal": "start wt"
            }
            
            if app_name in app_map:
                os.system(app_map[app_name])
            else:
                # PowerShell Start Menu App search & launch (solves 'Windows cannot find' error completely)
                ps_script = f"""
                $app = Get-StartApps | Where-Object {{$_.Name -like '*{app_name}*'}} | Select-Object -First 1
                if ($app) {{
                    Start-Process "shell:AppsFolder\\$($app.AppID)"
                }} else {{
                    Start-Process "{app_name}" -ErrorAction SilentlyContinue
                }}
                """
                subprocess.run(["powershell", "-Command", ps_script], capture_output=True)
                    
            return f"Launching {app_name}, Sir."

        # 5. Hardware Controls (Brightness & Volume)
        elif "brightness" in text:
            if "max" in text or "full" in text:
                level = 100
            elif "low" in text or "zero" in text:
                level = 10
            else:
                level = 50
            ps_command = f"(Get-WmiObject -Namespace root/WMI -Class WmiMonitorBrightnessMethods).WmiSetBrightness(1, {level})"
            subprocess.run(["powershell", "-Command", ps_command], capture_output=True)
            return f"Display brightness adjusted to {level} percent, Sir."

        elif "volume" in text:
            if "max" in text or "full" in text:
                os.system("powershell (New-Object -ComObject WScript.Shell).SendKeys([char]175)")
                return "Audio levels maximized, Sir."
            elif "mute" in text:
                os.system("powershell (New-Object -ComObject WScript.Shell).SendKeys([char]173)")
                return "Audio muted, Sir."

        elif text.startswith("run ") or text.startswith("execute "):
            cmd = text.replace("run ", "").replace("execute ", "").strip()
            os.system(cmd)
            return f"Executing system instruction: {cmd}, Sir."

    except Exception as e:
        return f"Hardware override failed, Sir. [{e}]"
        
    return None

def ask_jarvis(prompt, history):
    start_time = time.time()
    
    clean_prompt = prompt.strip()
    if not clean_prompt:
        return

    action_result = execute_stark_action(clean_prompt)
    if action_result:
        print(f"\nJARVIS: {action_result}")
        print(f"   [Execution Latency: {time.time() - start_time:.2f}s]")
        return

    history.append({'role': 'user', 'content': clean_prompt})

    try:
        print("\nJARVIS: ", end="", flush=True)
        response = ollama.chat(
            model='llama3.2', 
            messages=history,
            stream=True
        )
        
        full_response = ""
        for chunk in response:
            msg = chunk.get('message', {})
            content = msg.get('content', '')
            if content:
                print(content, end='', flush=True)
                full_response += content
            
        history.append({'role': 'assistant', 'content': full_response})
        
        elapsed = time.time() - start_time
        print(f"\n   [Latency: {elapsed:.2f}s]")
        
    except Exception as e:
        print(f"\nJARVIS: Core error encountered, Sir. [{e}]")

if __name__ == "__main__":
    print("--------------------------------------------------")
    print("JARVIS Core Online. StartMenu App Resolver Active.")
    print("--------------------------------------------------")
    
    chat_history = [
        {
            'role': 'system',
            'content': "You are J.A.R.V.I.S., Tony Stark's AI. Be extremely concise, dryly sarcastic, futuristic. Under 2 sentences. Address user as 'Sir'."
        }
    ]

    while True:
        try:
            user_input = input("\nSir, command: ")
            if user_input.lower().strip() in ['exit', 'shutdown', 'bye']:
                print("JARVIS: Systems going offline, Sir.")
                break
            
            ask_jarvis(user_input, chat_history)
        except KeyboardInterrupt:
            print("\nJARVIS: Emergency shutdown initiated, Sir.")
            break