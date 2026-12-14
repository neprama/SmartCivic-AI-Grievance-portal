import zipfile
import xml.etree.ElementTree as ET

docx_path = r"c:\College work\TY\ERI\FF_180__0 (1).docx"

with zipfile.ZipFile(docx_path) as docx:
    tree = ET.fromstring(docx.read('word/document.xml'))
    ns = {'w': 'http://schemas.openxmlformats.org/wordprocessingml/2006/main'}
    
    # Let's inspect paragraphs and tables
    body = tree.find('w:body', ns)
    if body is not None:
        for elem in body:
            tag = elem.tag.split('}')[-1]
            if tag == 'p':
                texts = [node.text for node in elem.iter(f"{{{ns['w']}}}t") if node.text]
                if texts:
                    print("[P]:", ''.join(texts))
            elif tag == 'tbl':
                print("\n--- TABLE START ---")
                for row in elem.iter(f"{{{ns['w']}}}tr"):
                    row_texts = []
                    for cell in row.iter(f"{{{ns['w']}}}tc"):
                        cell_p = []
                        for p in cell.iter(f"{{{ns['w']}}}p"):
                            cell_p_text = ''.join([t.text for t in p.iter(f"{{{ns['w']}}}t") if t.text])
                            if cell_p_text:
                                cell_p.append(cell_p_text)
                        row_texts.append(' | '.join(cell_p))
                    print(" | ".join(row_texts))
                print("--- TABLE END ---\n")
