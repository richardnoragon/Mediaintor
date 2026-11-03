"""Generate an auditable dialog inventory with five runnable cases per entry."""
import ast,json
from pathlib import Path

CASES={
 'export': ['Load export configuration 1 and export all records as JSON','Load configuration 2 and export filtered results','Check sample 3 and export selected records with configuration 3','Load configuration 4 and verify file-path inclusion','Load configuration 5, change fields and cancel the save-file dialog'],
 'document': ['Load Case 1 from the matching document-interactions operation folder and process it','Load Case 2; compare outputs and verify originals remain unchanged','Load Case 3; inspect its prepared job history and outputs','Load Case 4; cancel confirmation and verify no extra job was created','Load Case 5; run or retry the job and inspect the error log and output selection'],
 'office': ['Open prepared Writer working copy 1, edit and save without changing its original','Open prepared Calc working copy 2, edit cells and save','Open prepared Impress working copy 3, edit a slide and save','Open working copy 4, modify it and cancel the Office close prompt','Open working copy 5, close Document-inator and verify the Office window remains independent'],

 'import': ['Copy case 1 and verify its source remains','Move case 2 and verify its source disappears','Link case 3 and verify its source remains','Import a Duplicate case and review duplicate handling','Cancel case 5 before applying and verify no new record'],
 'report': ['Load preference 1 and generate a report','Load preference 2 and save HTML to Case 2','Load preference 3 and save RTF to Case 3','Load preference 4 and copy the report to clipboard','Load preference 5 and print to PDF or cancel the print dialog'],
 'metadata': ['Open sample 1, edit a title and save','Open sample 2, edit a domain field then discard','Open sample 3, make an invalid required-field value and verify validation','Open sample 4, change notes then cancel close review','Open sample 5, save and reopen to verify persistence'],
 'edition': ['Select edition 1 and inspect its copies','Edit edition 2 then save and reopen','Select edition 3 and inspect a physical copy','Edit edition 4 then cancel','Select edition 5 and review remove confirmation; cancel'],
 'file': ['Select file in Case 1 and accept','Select file in Case 2 and cancel','Browse Case 3 then return to the previous folder','Select a file from Case 4 with spaces in its name','Choose Case 5 and verify the expected extension filter'],
 'settings': ['Change one appearance setting then apply','Change database selection then cancel','Inspect module-specific database details','Change file import preference to Copy and verify','Restore the original setting or reset the lab'],
 'download': ['Search using the title of sample 1','Search using a deliberately nonexistent identifier','Cancel the provider dialog before accepting','Review Keep on a matching result without saving','Review Overwrite and Merge differences before cancelling'],
 'generic': ['Open from sample 1 and inspect displayed values','Open from sample 2 and follow the primary action where applicable','Open from sample 3 and use Cancel or Close','Open from sample 4 and verify keyboard focus and navigation','Open from sample 5, resize the dialog and verify legibility'],
}

def create(root,source):
 entries=[]
 for path in sorted((source/'mediainator').glob('*.py')):
  tree=ast.parse(path.read_text())
  for node in ast.walk(tree):
   if isinstance(node,ast.ClassDef) and any(isinstance(b,ast.Name) and b.id in ('QDialog','DraftEditor','AppearanceDialog') for b in node.bases):
    entries.append((path.name,node.name,node.lineno))
   elif isinstance(node,(ast.FunctionDef,ast.AsyncFunctionDef)):
    if any(isinstance(c,ast.Call) and ((isinstance(c.func,ast.Name) and c.func.id in ('QDialog','QMessageBox')) or (isinstance(c.func,ast.Attribute) and isinstance(c.func.value,ast.Name) and c.func.value.id in ('QFileDialog','QInputDialog','QMessageBox'))) for c in ast.walk(node)):
     entries.append((path.name,node.name,node.lineno))
 output=[]
 for file,name,line in sorted(set(entries)):
  text=(file+' '+name).lower()
  kind=('office' if file=='document_ui.py' and 'office' in name else 'document' if file=='document_ui.py' else 'export' if 'export' in name else next((k for k in ('download','import','report','edition','metadata','settings','file') if k in text),'generic'))
  output.append(dict(source=f'mediainator/{file}:{line}',dialog=name,category=kind,cases=CASES[kind],
      note='Online provider availability/results require manual testing; no credentials are seeded.' if kind=='download' else 'Use the module’s sample records and Case 1–5 input/output folders. Confirmations use scenarios rather than stored records.'))
 (root/'dialog-test-cases.json').write_text(json.dumps(output,indent=2))
 lines=['# Five-case dialog checklist','',f'{len(output)} dialog classes and dialog-producing methods inventoried from the current source. Each entry has five manual scenarios. Inherited base classes and nested prompts may share the owning workflow. This is a test checklist, not a claim that every scenario has already passed.','',
 'Use active samples 1–5; collection Trash also has five records. Each module has Case 1–5 input, export and report folders. Report preferences and saved workspaces have five slots. Some guide-dependent metadata commands remain disabled. Use Reset Sample Lab to repeat destructive scenarios.','']
 for entry in output:
  lines+=['## '+entry['dialog']+' — '+entry['source'],'',entry['note'],'']+[f'- [ ] {i}. {case}' for i,case in enumerate(entry['cases'],1)]+['']
 (root/'DIALOG TEST CASES.md').write_text('\n'.join(lines))
 return len(output)
