import os
import re
import subprocess
import sys
from rich.console import Console
from rich.markdown import Markdown
from browser_bridge import BrowserBridge

console = Console()

def execute_shell(command: str) -> str:
    console.print(f"\n[yellow]⚡ Shell Command Request:[/yellow] {command}")
    confirm = console.input("[bold red]Run this command? [y/N]: [/bold red]")
    if confirm.lower() != 'y':
        return "[TOOL OUTPUT] User rejected shell execution."
    
    try:
        result = subprocess.run(command, shell=True, capture_output=True, text=True, timeout=120)
        output = result.stdout + result.stderr
        return f"[TOOL OUTPUT]\n{output}"
    except Exception as e:
        return f"[TOOL OUTPUT] Error executing command: {str(e)}"

def write_file(path: str, content: str) -> str:
    try:
        os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
        with open(path, "w", encoding="utf-8") as f:
            f.write(content)
        console.print(f"[green]✔ Created file:[/green] {path}")
        return f"[TOOL OUTPUT] Successfully wrote file {path}"
    except Exception as e:
        return f"[TOOL OUTPUT] Error writing file: {str(e)}"

def edit_file(path: str, search: str, replace: str) -> str:
    try:
        if not os.path.exists(path):
            return f"[TOOL OUTPUT] Error: File {path} does not exist."
        with open(path, "r", encoding="utf-8") as f:
            content = f.read()
        
        if search not in content:
            return f"[TOOL OUTPUT] Error: Search block not found in {path}."
        
        new_content = content.replace(search, replace, 1)
        with open(path, "w", encoding="utf-8") as f:
            f.write(new_content)
        console.print(f"[green]✔ Patched file:[/green] {path}")
        return f"[TOOL OUTPUT] Successfully patched file {path}"
    except Exception as e:
        return f"[TOOL OUTPUT] Error editing file: {str(e)}"

def parse_and_execute_tool(response: str) -> tuple[str, bool]:
    # Check for <done> tag
    done_match = re.search(r"<done>(.*?)</done>", response, re.DOTALL)
    if done_match:
        console.print(f"\n[bold green]🎉 Product Ready:[/bold green] {done_match.group(1)}")
        return "", True

    # Check for <shell>
    shell_match = re.search(r"<shell>(.*?)</shell>", response, re.DOTALL)
    if shell_match:
        return execute_shell(shell_match.group(1).strip()), False

    # Check for <write_file>
    write_match = re.search(r'<write_file path="(.*?)">(.*?)</write_file>', response, re.DOTALL)
    if write_match:
        return write_file(write_match.group(1).strip(), write_match.group(2)), False

    # Check for <edit_file>
    edit_match = re.search(r'<edit_file path="(.*?)"><search>(.*?)</search><replace>(.*?)</replace></edit_file>', response, re.DOTALL)
    if edit_match:
        return edit_file(edit_match.group(1).strip(), edit_match.group(2), edit_match.group(3)), False

    return "", False

def main():
    if not os.path.exists("prompt.txt"):
        console.print("[red]Error: prompt.txt not found![/red]")
        sys.exit(1)
        
    with open("prompt.txt", "r", encoding="utf-8") as f:
        system_prompt = f.read()

    bridge = BrowserBridge()
    console.print("[cyan]🚀 Starting Browser Bridge to arena.ai...[/cyan]")
    bridge.start()
    
    console.print("[yellow]Please log into the website in the opened browser window if prompted, then press Enter here to begin.[/yellow]")
    input()

    # Seed the chat with system instructions
    console.print("[cyan]Injecting system prompt...[/cyan]")
    initial_response = bridge.send_message(system_prompt)
    
    user_goal = console.input("\n[bold cyan]What product or feature would you like to build today? [/bold cyan]")
    current_input = f"User Goal: {user_goal}"

    while True:
        console.print(f"\n[dim]Sending to web chat...[/dim]")
        ai_response = bridge.send_message(current_input)
        
        console.print("\n[bold magenta]🤖 AI Agent Response:[/bold magenta]")
        console.print(Markdown(ai_response))

        tool_output, is_done = parse_and_execute_tool(ai_response)
        if is_done:
            break

        if tool_output:
            current_input = tool_output
        else:
            # If no tool tag was outputted, prompt the agent to continue or take action
            current_input = console.input("\n[bold cyan]Your feedback / next instruction (or leave blank to tell agent to proceed): [/bold cyan]")
            if not current_input:
                current_input = "Continue executing your plan using tool tags."

    bridge.close()

if __name__ == "__main__":
    main()
