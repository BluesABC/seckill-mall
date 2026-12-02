"""PDF文字提取入口：保留页码；空文字页明确拒绝，不以源Markdown冒充转换。"""
import argparse
import hashlib
import json
from pathlib import Path
from pypdf import PdfReader


def convert(pdf, output):
    pdf=Path(pdf);reader=PdfReader(pdf)
    if reader.is_encrypted:raise ValueError('Encrypted PDF is not supported')
    pages=[]
    for number,page in enumerate(reader.pages,1):
        text=(page.extract_text() or '').strip()
        if len(text)<30:raise ValueError(f'Page {number} has insufficient text; OCR required')
        pages.append(f'## PDF第{number}页\n\n【演示数据，非真实业绩】\n'+text)
    meta={'id':'sales-2026q3-pdf-demo','title':'2026年第三季度销售排行PDF转换示例','version':'1','status':'published','visibility':'internal','data_kind':'demo','period':'2026Q3','source_pdf':pdf.name,'source_sha256':hashlib.sha256(pdf.read_bytes()).hexdigest()}
    destination=Path(output);destination.parent.mkdir(parents=True,exist_ok=True)
    destination.write_text('<!-- '+json.dumps(meta,ensure_ascii=False)+' -->\n'+'\n\n'.join(pages)+'\n',encoding='utf-8')
    return {'pages':len(pages),'characters':sum(len(x) for x in pages),'source_pdf':pdf.name,'sha256':meta['source_sha256']}

if __name__=='__main__':
    parser=argparse.ArgumentParser(description='仅用于本项目季度销售演示PDF，不自动发布任意上传文件')
    parser.add_argument('pdf',type=Path);parser.add_argument('--output',required=True,type=Path)
    args=parser.parse_args();print(json.dumps(convert(args.pdf,args.output),ensure_ascii=False,indent=2))
