from fastapi import FastAPI, UploadFile, File, Form, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pathlib import Path
import json, csv, time
from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas
try:
    import fitz
except Exception:
    fitz = None
try:
    import docx
except Exception:
    docx = None
from src.algorithms import analyze_texts

BASE = Path(__file__).parent
OUT = BASE / 'outputs'; REP = BASE / 'reports'
OUT.mkdir(exist_ok=True); REP.mkdir(exist_ok=True)
app = FastAPI(title='Plagiarism Detector API')
app.add_middleware(CORSMiddleware, allow_origins=['*'], allow_methods=['*'], allow_headers=['*'])

@app.get('/')
def root():
    return {'status':'running','message':'Plagiarism Detector API is running'}

def read_upload(file: UploadFile):
    data = file.file.read()
    name = (file.filename or '').lower()
    if name.endswith('.txt') or name.endswith('.md'):
        return data.decode('utf-8', errors='ignore')
    if name.endswith('.pdf'):
        if not fitz: raise HTTPException(400, 'PDF support not installed. Run pip install PyMuPDF')
        tmp = BASE / f'_tmp_{int(time.time()*1000)}.pdf'; tmp.write_bytes(data)
        text=[]
        with fitz.open(tmp) as pdf:
            for page in pdf: text.append(page.get_text())
        tmp.unlink(missing_ok=True)
        return '\n'.join(text)
    if name.endswith('.docx'):
        if not docx: raise HTTPException(400, 'DOCX support not installed. Run pip install python-docx')
        tmp = BASE / f'_tmp_{int(time.time()*1000)}.docx'; tmp.write_bytes(data)
        document = docx.Document(tmp)
        text='\n'.join(p.text for p in document.paragraphs)
        tmp.unlink(missing_ok=True)
        return text
    raise HTTPException(400, 'Unsupported file type. Use TXT, PDF, or DOCX.')

def save_reports(result):
    stamp=time.strftime('%Y%m%d_%H%M%S')
    json_path=OUT/f'similarity_result_{stamp}.json'
    csv_path=OUT/f'analysis_summary_{stamp}.csv'
    txt_path=OUT/f'matched_phrases_{stamp}.txt'
    pdf_path=REP/f'plagiarism_report_{stamp}.pdf'
    json_path.write_text(json.dumps(result, indent=2), encoding='utf-8')
    with csv_path.open('w', newline='', encoding='utf-8') as f:
        w=csv.writer(f); w.writerow(['Metric','Value'])
        w.writerow(['Overall Similarity', result['overall_similarity']])
        w.writerow(['Risk Level', result['risk_level']])
        for k,v in result['scores'].items(): w.writerow([k,v])
        for k,v in result['counts'].items(): w.writerow([k,v])
    txt_path.write_text('\n'.join(result['matched_phrases']) or 'No major matched phrase detected.', encoding='utf-8')
    c=canvas.Canvas(str(pdf_path), pagesize=A4); width,height=A4; y=height-55
    c.setFont('Helvetica-Bold',18); c.drawString(50,y,'Plagiarism Detection Report'); y-=35
    c.setFont('Helvetica',12); c.drawString(50,y,f"Overall Similarity: {result['overall_similarity']}%"); y-=22
    c.drawString(50,y,f"Risk Level: {result['risk_level']}"); y-=22
    c.drawString(50,y,f"Summary: {result['summary']}"); y-=32
    c.setFont('Helvetica-Bold',13); c.drawString(50,y,'Matched Evidence:'); y-=24
    c.setFont('Helvetica',10)
    for i,p in enumerate(result['matched_phrases'][:12],1):
        line=f'{i}. {p[:95]}'
        c.drawString(55,y,line); y-=18
        if y<60: c.showPage(); y=height-55; c.setFont('Helvetica',10)
    c.save()
    result['report_files']={'json':str(json_path),'csv':str(csv_path),'txt':str(txt_path),'pdf':str(pdf_path)}
    return result

@app.post('/api/analyze')
async def analyze(
    original_text: str = Form(''),
    submitted_text: str = Form(''),
    original_file: UploadFile | None = File(None),
    submitted_file: UploadFile | None = File(None)
):
    if original_file: original_text = read_upload(original_file)
    if submitted_file: submitted_text = read_upload(submitted_file)
    if len(original_text.strip()) < 20 or len(submitted_text.strip()) < 20:
        raise HTTPException(400, 'Please upload or paste both original and submitted text with at least 20 characters.')
    result=analyze_texts(original_text, submitted_text)
    return save_reports(result)
