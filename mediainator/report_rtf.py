"""Portable RTF export of the report's displayed text and basic formatting."""
import struct


def rtf_text(text):
    result=[]
    for char in text:
        if char in '\\{}': result.append('\\'+char)
        elif char == '\t': result.append('\\tab ')
        elif char in '\n\u2028\u2029': result.append('\\line ')
        elif 32 <= ord(char) < 127: result.append(char)
        else:
            # RTF Unicode escapes contain signed UTF-16 code units, including
            # surrogate pairs for characters outside the Basic Multilingual Plane.
            result.extend('\\u'+str(unit)+'?' for unit in struct.unpack('<'+'h'*(len(char.encode('utf-16-le'))//2),char.encode('utf-16-le')))
    return ''.join(result)


def document_rtf(document):
    parts=[r'{\rtf1\ansi\ansicpg1252\deff0\uc1{\fonttbl{\f0\fswiss Arial;}}'+'\n']
    block=document.begin()
    while block.isValid():
        fmt=block.blockFormat()
        indent=max(0,round(fmt.leftMargin()*15))
        parts.append(r'\pard\f0\fs24'+f'\\li{indent}\\sa120 ')
        listing=block.textList()
        if listing:
            from PyQt6.QtGui import QTextListFormat
            style=listing.format().style()
            if style in (QTextListFormat.Style.ListDisc,QTextListFormat.Style.ListCircle,QTextListFormat.Style.ListSquare):prefix='• '
            else:prefix=listing.itemText(block)+' '
            parts.append(rtf_text(prefix))
        iterator=block.begin()
        while not iterator.atEnd():
            fragment=iterator.fragment()
            if fragment.isValid():
                char=fragment.charFormat();size=char.fontPointSize()
                if size<=0:size=document.defaultFont().pointSizeF()
                if size<=0:size=12
                parts.append('{'+f'\\fs{round(size*2)}'+('\\b' if char.fontWeight()>=600 else '')+
                    ('\\i' if char.fontItalic() else '')+('\\ul' if char.fontUnderline() else '')+' '+rtf_text(fragment.text())+'}')
            iterator+=1
        parts.append('\\par\n');block=block.next()
    parts.append('}')
    return ''.join(parts)
