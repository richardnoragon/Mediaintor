"""Five non-network metadata scenarios per eligible module; never seed consent or keys."""
from pathlib import Path
import json


def create(root):
    from mediainator.online_metadata import BUILTINS,STRUCTURED
    target=Path(root)/'online-metadata-interactions'
    if target.exists():raise ValueError('Metadata examples already exist.')
    types={'recipeinator':'Recipe','gameinator':'VideoGame','pictureinator':'ImageObject','videoinator':'VideoObject'}
    cases=[
      ('Decline','Leave consent at Ask, add a file, close the metadata prompt; verify local data is preserved.'),
      ('Keep','Allow the selected provider, load a matching result, choose Keep; verify current fields remain.'),
      ('Overwrite','Load a result, select Overwrite, inspect differences, Save; verify private notes/ratings remain.'),
      ('Merge','Create a conflicting title, load a result, choose Merge and resolve each difference; Save and reopen.'),
      ('Websites and cancel','Add a manual HTTPS website; cancel a lookup or return no matches; verify no metadata changes. Forget source approvals and select Do not look up metadata online.')]
    for module in BUILTINS:
        for i,(name,instruction) in enumerate(cases,1):
            folder=target/module/f'Case {i}';folder.mkdir(parents=True)
            value=dict(module=module,case=i,name=name,instructions=instruction,provider=BUILTINS[module][0][1],
                       existing={'title':f'Local example {i}','notes':'Private note to retain','rating':5},
                       incoming={'title':f'Downloaded example {i}'},network='No request is made by this fixture. Use your own API access and explicit consent for live testing.')
            (folder/'scenario.json').write_text(json.dumps(value,indent=2)+'\n')
            if module in STRUCTURED:
                obj={'@context':'https://schema.org','@type':types[module],'name':f'Structured example {i}',
                     'author':{'@type':'Person','name':'Sample author'},'description':'Synthetic testing metadata.'}
                if module=='recipeinator':obj.update(recipeIngredient=['1 cup water','2 cups flour'],recipeInstructions=[{'@type':'HowToStep','text':'Mix the ingredients.'}])
                (folder/'source-page.html').write_text('<!doctype html><script type="application/ld+json">'+json.dumps(obj)+'</script>')
    (target/'README.txt').write_text(
        'Five cases for each of eleven eligible modules. Document and Organize are excluded.\n'
        'Use existing Case 1-5 import files in this lab. The accompanying scenarios test consent, Keep, Overwrite, Merge, manual websites, cancellation and no-match handling.\n'
        'Source-page HTML files are offline parser examples, not hosted websites; live structured lookup requires an approved HTTPS publisher/creator URL.\n'
        'Numista and TMDb require your own credentials; none are seeded. Provider responses may change. No online consent is enabled by these fixtures.\n'
        'Reset restores the baseline preferences and fixtures. Unsaved API credentials exist only until the module process exits.\n')
    return target
