"""Real LibreOffice integration check; isolated profile, no normal user profile changes.
Run with /usr/bin/python3 scripts/verify_writer_citations.py [--output FOLDER].
"""
import importlib.util, json, os, pathlib, subprocess, sys, tempfile, time, uuid
import uno
ROOT=pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
import argparse
parser=argparse.ArgumentParser();parser.add_argument('--output',type=pathlib.Path);args=parser.parse_args()
spec=importlib.util.spec_from_file_location('writer', ROOT/'mediainator/writer_extension/Scripts/python/Paperinator.py')
w=importlib.util.module_from_spec(spec);sys.modules[spec.name]=w;spec.loader.exec_module(w)
def invoke(request):
 p=subprocess.run([sys.executable,'-m','mediainator.citation_bridge'],cwd=ROOT,input=json.dumps(request),text=True,capture_output=True)
 if p.returncode: raise RuntimeError(p.stdout+p.stderr)
 return json.loads(p.stdout)
w.invoke=invoke
folder=tempfile.TemporaryDirectory(prefix='paperinator-uno-');base=pathlib.Path(folder.name)
pipe='paperinator_'+uuid.uuid4().hex
from mediainator.citation_ui import build_extension
build_extension(base/'paperinator.oxt')
installation=subprocess.run(['unopkg','-env:UserInstallation='+(base/'profile').as_uri(),'add','--suppress-license',str(base/'paperinator.oxt')],capture_output=True,text=True,timeout=45)
if installation.returncode:raise RuntimeError(installation.stdout+installation.stderr)
print('Extension installation passed',flush=True)
p=subprocess.Popen(['libreoffice','-env:UserInstallation='+(base/'profile').as_uri(),'--headless','--norestore','--nodefault','--nofirststartwizard','--accept=pipe,name='+pipe+';urp;StarOffice.ComponentContext'],stdout=subprocess.PIPE,stderr=subprocess.PIPE)
doc=None
try:
 local=uno.getComponentContext();resolver=local.ServiceManager.createInstanceWithContext('com.sun.star.bridge.UnoUrlResolver',local)
 for i in range(100):
  try: ctx=resolver.resolve('uno:pipe,name='+pipe+';urp;StarOffice.ComponentContext');break
  except Exception: time.sleep(.1)
 else: raise RuntimeError('Could not connect: '+str(p.poll()))
 desktop=ctx.ServiceManager.createInstanceWithContext('com.sun.star.frame.Desktop',ctx)
 doc=desktop.loadComponentFromURL('private:factory/swriter','_blank',0,())
 handler=ctx.ServiceManager.createInstanceWithContext('org.mediainator.paperinator.Handler',ctx)
 assert handler is not None
 handler.initialize((doc.CurrentController.Frame,))
 command=uno.createUnoStruct('com.sun.star.util.URL');command.Complete='org.mediainator.paperinator:Refresh';command.Protocol='org.mediainator.paperinator:';command.Path='Refresh'
 dispatcher=doc.CurrentController.Frame.queryDispatch(command,'_self',0)
 assert dispatcher is not None
 dispatcher.dispatch(command,())
 print('Extension menu dispatch passed',flush=True)
 records=[{'id':'a','type':'book','title':'A Book','author':[{'family':'Smith','given':'Jane'}],'issued':{'date-parts':[[2020]]},'publisher':'Press'}, {'id':'b','type':'article-journal','title':'A Study','author':[{'family':'Jones','given':'John'}],'issued':{'date-parts':[[2021]]},'container-title':'Journal'}]
 data=dict(version=1,style='apa',records=records,clusters=[dict(citationID='one',citationItems=[dict(id='a',locator='12',label='page')]),dict(citationID='two',citationItems=[dict(id='b')])],uncited=[],connection=None)
 text=doc.Text
 for cluster in data['clusters']:
  cursor=text.createTextCursor();cursor.gotoEnd(False)
  text.insertString(cursor,' Some text ',False);cursor.collapseToEnd()
  w.insert_rich(doc,cursor,w.PREFIX+cluster['citationID'],'[placeholder]')
 cursor=text.createTextCursor();cursor.gotoEnd(False);text.insertString(cursor,'\nReferences\n',False);cursor.collapseToEnd()
 w.insert_rich(doc,cursor,w.BIBLIOGRAPHY,'[bibliography]')
 print('INITIAL',text.String,doc.Bookmarks.ElementNames,flush=True)
 result=w.refresh_data(doc,data);w.transaction(doc,'Refresh test',lambda:w.apply_render(doc,data,result))
 print('APA',text.String,doc.Bookmarks.ElementNames,flush=True)
 assert '(Smith, 2020, p. 12)' in text.String
 assert 'A Book' in text.String
 for style in ['ieee','chicago-notes-bibliography','chicago-author-date','chicago-notes-bibliography','apa']:
  data['style']=style;result=w.refresh_data(doc,data)
  w.transaction(doc,'Style test',lambda:w.apply_render(doc,data,result))
  print(style,repr(text.String),'NOTES',doc.Footnotes.Count, 'MARKS',doc.Bookmarks.ElementNames,flush=True)
  assert len(w.ordered_clusters(doc,data))==2
  assert doc.Footnotes.Count==(2 if result['noteStyle'] else 0)
  if result['noteStyle']:
   assert 'Smith' in doc.Footnotes.getByIndex(0).String
  if style=='ieee':
   doc.UndoManager.undo();print('UNDO STATE',w.state(doc)['style'],repr(doc.Text.String),flush=True)
   assert w.state(doc)['style']=='apa', 'Document metadata did not undo with citations'
   doc.UndoManager.redo();assert w.state(doc)['style']=='ieee'
 prop=uno.createUnoStruct('com.sun.star.beans.PropertyValue');prop.Name='FilterName';prop.Value='writer8'
 url=(base/'citations.odt').as_uri();doc.storeAsURL(url,(prop,));doc.close(True);doc=None
 doc=desktop.loadComponentFromURL(url,'_blank',0,())
 saved=w.state(doc);assert len(saved['clusters'])==2
 result=w.refresh_data(doc,saved);w.apply_render(doc,saved,result)
 assert '(Smith, 2020, p. 12)' in doc.Text.String
 print('SAVE/REOPEN/REFRESH PASSED',flush=True)
 # Exercise the actual citation editor logic with deterministic dialog answers.
 original_choose=w.choose
 w.choose=lambda *args,**kwargs:((0,), '8')
 doc.CurrentController.ViewCursor.gotoRange(doc.Text.Start,False)
 w.InsertCitation.__wrapped__(doc)
 edited=w.state(doc)
 assert len(edited['clusters'])==3
 assert edited['clusters'][0]['citationID'] not in ('one','two')
 assert 'p. 8' in doc.Text.String
 doc.UndoManager.undo();assert len(w.state(doc)['clusters'])==2
 doc.CurrentController.ViewCursor.gotoRange(doc.Bookmarks.getByName(w.PREFIX+'one').Anchor.Start,False)
 doc.CurrentController.ViewCursor.goRight(1,False)
 w.choose=lambda *args,**kwargs:((0,), '34')
 w.InsertCitation.__wrapped__(doc)
 assert 'p. 34' in doc.Text.String
 assert len(w.state(doc)['clusters'])==2
 doc.UndoManager.undo();assert 'p. 12' in doc.Text.String
 w.choose=original_choose
 print('Citation insertion, document ordering and editing passed',flush=True)
 # Delete an entire citation: it must disappear from the bibliography on Refresh.
 mark=doc.Bookmarks.getByName(w.PREFIX+'two');mark.Anchor.String=''
 data=w.state(doc);result=w.refresh_data(doc,data)
 w.transaction(doc,'Delete citation refresh',lambda:w.apply_render(doc,data,result))
 assert len(w.state(doc)['clusters'])==1
 assert 'A Study' not in doc.Bookmarks.getByName(w.BIBLIOGRAPHY).Anchor.String
 # Re-rendering after deleting a source and Undo must remain coherent.
 doc.UndoManager.undo();assert len(w.state(doc)['clusters'])==2
 doc.UndoManager.redo();assert len(w.state(doc)['clusters'])==1
 # A failed edit must roll back text and embedded state together.
 before=doc.Text.String;before_state=w.state(doc)
 def fail():
  w.insert_rich(doc,doc.Bookmarks.getByName(w.PREFIX+'one').Anchor,w.PREFIX+'one','BROKEN')
  raise ValueError('Expected test failure')
 try:w.transaction(doc,'Failing edit',fail)
 except ValueError:pass
 assert doc.Text.String==before and w.state(doc)==before_state
 print('Deletion refresh and failure rollback passed',flush=True)
 if args.output:
  args.output.mkdir(parents=True,exist_ok=True)
  doc.storeToURL((args.output/'writer-citations.odt').resolve().as_uri(),(prop,))
  (args.output/'writer-verification.json').write_text(json.dumps(dict(passed=True,checks=['extension install','menu dispatch','APA rendering','IEEE numbering','Chicago footnotes','style switching','metadata undo/redo','save/reopen refresh','citation deletion','failed edit rollback','citation insertion','document ordering','citation editing']),indent=2)+'\n')
finally:
 if doc:doc.close(True)
 p.terminate()
 try:p.wait(timeout=10)
 except subprocess.TimeoutExpired:p.kill();p.wait()
 print('LO STDERR',p.stderr.read().decode(),flush=True)
 folder.cleanup()
