import zipfile
import xml.etree.ElementTree as ET
import os

def extract_text_from_docx(docx_path):
    try:
        with zipfile.ZipFile(docx_path) as z:
            content = z.read('word/document.xml')
        
        root = ET.fromstring(content)
        ns = {'w': 'http://schemas.openxmlformats.org/wordprocessingml/2006/main'}
        
        paragraphs = []
        for p in root.findall('.//w:p', ns):
            texts = [t.text for t in p.findall('.//w:t', ns) if t.text]
            if texts:
                paragraphs.append(''.join(texts))
        
        return '\n'.join(paragraphs)
    except Exception as e:
        return f"Error: {e}"

if __name__ == "__main__":
    path = r'c:\Users\thoma\Trading\Strategies\The Blueprint\The_Golden_Model_Full_Specification.docx'
    text = extract_text_from_docx(path)
    with open('strategy_spec.txt', 'w', encoding='utf-8') as f:
        f.write(text)
    print("Done")
