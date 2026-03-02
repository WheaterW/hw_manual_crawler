import re
import json
import os
from bs4 import BeautifulSoup

def extract_info(html_content):
    soup = BeautifulSoup(html_content, 'html.parser')
    
    # Extract page title
    page_title = soup.find('h1', class_='topicTitle-h1').text.strip()
    
    # Extract function definition
    func_def_elements = soup.find('div', class_='clifuncbody').find_all('p')
    func_def = ""
    for p in func_def_elements:
        if p.text.strip():
            func_def += p.text.strip() + " "
    func_def = func_def.strip()
    
    # Extract CLI commands
    cli_format_div = soup.find('div', class_='cliformatbody')
    clis = []
    if cli_format_div:
        for p in cli_format_div.find_all('p'):
            # Only process paragraphs that contain cmdname spans
            cmdname_span = p.find('span', class_='cmdname')
            if cmdname_span:
                # Get the original text with formatting
                cli_text = ""
                for content in p.contents:
                    if isinstance(content, str):  # Plain text
                        # Add spaces around operators
                        text = content.strip()

                        cli_text += text
                    elif content.name == 'i':  # Italic text (variable names)
                        var_name = content.text.strip()
                        cli_text += f"<{var_name}>"
                    elif content.name == 'b':  # Bold text (including cmdname spans)
                        if content.find('span', class_='cmdname'):
                            cli_text += content.text.strip()
                        else:
                            cli_text += content.text.strip()
                    elif content.name == 'span' and 'cmdname' in content.get('class', []):
                        cli_text += content.text.strip()
                    elif content.name == 'strong':  # Strong text
                        cli_text += content.text.strip()
                
                cli_text = re.sub(r'(\[|\]|\{|\}|\|)', r' \1 ', cli_text)
                cli_text = re.sub(r'(\<)', r' \1', cli_text)
                cli_text = re.sub(r'(\>)', r'\1 ', cli_text)
                cli_text = re.sub(r'\s+', ' ', cli_text).strip()
                cli_text = re.sub(r'&\s*<\s*(\d+)\s*-\s*(\d+)\s*>', r'&<\1-\2>', cli_text)
                # Clean up extra spaces
                cli_text = re.sub(r'\s+', ' ', cli_text).strip()
                if cli_text:
                    clis.append(cli_text)
    
    # Extract parent view
    view_div = soup.find('div', class_='cliviewbody')
    parent_view = []
    if view_div:
        for p in view_div.find_all('p'):
            parent_view.append(p.text.strip())
    
    # Extract parameter definitions
    param_div = soup.find('div', class_='cliparambody')
    para_def = []
    if param_div:
        table = param_div.find('table')
        if table:
            rows = table.find_all('tr')[1:]  # Skip the header row
            for row in rows:
                cells = row.find_all('td')
                if len(cells) >= 3:
                    # Get parameter name (first cell)
                    param_cell = cells[0]
                    param_text = ""
                    for content in param_cell.contents:
                        if isinstance(content, str):
                            # Add spaces around operators
                            text = content.strip()
                            param_text += text
                        elif content.name == 'i':  # Italic text
                            var_name = content.text.strip()
                            param_text += f"<{var_name}>"
                        elif content.name == 'strong' or content.name == 'b':  # Bold text
                            param_text += content.text.strip()
                    
                    # Skip rows with empty parameter names
                    param_text = param_text.strip()
                    param_text = re.sub(r'(\[|\]|\{|\}|\|)', r' \1 ', param_text)
                    param_text = re.sub(r'(\<)', r' \1', param_text)
                    param_text = re.sub(r'(\>)', r'\1 ', param_text)
                    param_text = re.sub(r'&\s*<\s*(\d+)\s*-\s*(\d+)\s*>', r'&<\1-\2>', param_text)
                    # Clean up extra spaces
                    param_text = re.sub(r'\s+', ' ', param_text).strip()
                    if not param_text:
                        continue
                    
                    # Get description (second cell)
                    info = cells[1].text.strip()
                    
                    # Get value information (third cell)
                    value = cells[2].text.strip()
                    
                    # Combine description and value information
                    combined_info = info
                    if value:
                        combined_info += "\n" + value
                    
                    para_def.append({
                        "Parameters": param_text,
                        "Info": combined_info
                    })
    
    # Extract examples
    examples_div = soup.find('div', class_='cliexamplebody')
    examples = []
    if examples_div:
        for ex_div in examples_div.find_all('div', class_='p'):
            pre = ex_div.find('pre', class_='screen')
            if pre:
                lines = []
                for line in pre.text.strip().split('\n'):
                    # Extract command lines
                    line = line.strip()
                    if '>' in line or ']' in line:
                        command_part = line.split('>')[1] if '>' in line else line.split(']')[1]
                        command = command_part.strip()
                        # Get the full line with prompt
                        full_line = line.strip()
                        if command:
                            lines.append(full_line)
                if lines:
                    examples.append(lines)
    
    # Extract extra information (usage guidelines)
    usage_div = soup.find('div', class_='clidescbody')
    extra_info = ""
    if usage_div:
        usage_scenario = usage_div.find(text=re.compile("Usage Scenario"))
        if usage_scenario:
            # Get the next paragraph or list item
            next_elem = usage_scenario.find_next(['p', 'li'])
            if next_elem:
                extra_info = next_elem.text.strip()
                # If it's a list, try to get more items
                if next_elem.name == 'li' and next_elem.find_parent('ul'):
                    ul = next_elem.find_parent('ul')
                    extra_info = ul.text.strip()
    
    # Create the JSON structure
    json_data = {
        "PageTitle": page_title,
        "FuncDef": func_def,
        "CLIs": clis,
        "ParentView": parent_view,
        "ParaDef": para_def,
        "Examples": examples,
        "ExtraInfo": extra_info
    }
    
    return json_data

def parse(filepath, newpath, basepath):
    # Sample usage - you would replace this with actual file reading
    with open(filepath, 'r', encoding='utf-8') as file:
        html_content = file.read()
    
    json_data = extract_info(html_content)
    
    # Pretty print JSON with indent
    formatted_json = json.dumps(json_data, indent=4)
    # print(formatted_json)
    
    # find path and change to json
    relative_path = os.path.relpath(filepath, start=basepath)
    savepath = os.path.join(newpath, relative_path)
    root, ext = os.path.splitext(savepath)
    if ext.lower() != '.json':
        savepath = root + '.json'
    
    print(f"savepath: {savepath}")
    print(f"newpath: {new_path}")
    print(f"relative: {relative_path}")
    
    dirpath = os.path.dirname(savepath)
    if dirpath:  # create path that do not exist yet
        os.makedirs(dirpath, exist_ok=True)
    with open(savepath, 'w+', encoding='utf-8') as f:
        f.write(formatted_json)

if __name__ == "__main__":
    base_path = "/root/corpus_collect/INTA-main/corpus/hw_CE8000/cmd_corpus/src"
    new_path = "/root/corpus_collect/INTA-main/corpus/hw_CE8000/cmd_corpus/json"
    for path, dir_list, file_list in os.walk(base_path):
        for file_name in file_list:
            if file_name.endswith(".html"):
                
                file = os.path.join(path, file_name)
                print(file)
                parse(file, new_path, base_path)


# nohup python html_to_json.py > cmd_json_parse_1.log 2>&1 &