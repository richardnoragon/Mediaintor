"""Five thumbnail-editing image sets, without modifying any existing catalog item."""
from pathlib import Path
from PyQt6.QtGui import QImage, QPainter, QColor
from PyQt6.QtWidgets import QApplication


def create(root):
    root=Path(root)/'thumbnail-interactions'
    if root.exists():raise ValueError('Thumbnail examples already exist.')
    app=QApplication.instance() or QApplication([])
    for i in range(1,6):
        case=root/f'Case {i}';case.mkdir(parents=True)
        for role,color in [('Metadata','darkred'),('Attachment','darkblue'),('Custom','darkgreen')]:
            image=QImage(320,420,QImage.Format.Format_RGB32);image.fill(QColor(color))
            painter=QPainter(image);painter.setPen(QColor('white'))
            painter.drawText(35,100,f'{role} image — Case {i}');painter.end()
            image.save(str(case/(role+'.png')))
    (root/'README.txt').write_text(
        'Five thumbnail scenarios, one per Case folder:\n'
        '1. Use the item metadata cover/poster or PDF first page as the automatic image.\n'
        '2. For collection modules, attach Attachment.png and confirm metadata artwork takes priority.\n'
        '3. Edit > Choose thumbnail > Custom.png; discard first and confirm no saved change.\n'
        '4. Repeat and Save; reopen the module and confirm the custom thumbnail persists.\n'
        '5. Edit > Use automatic > Save; confirm metadata/attachment/PDF-first-page returns.\n'
        'Book uses its Calibre Choose cover image editor. Organize and Document show no thumbnails.\n'
        'Use existing Paper sample PDFs for first-page rendering. Image files here are valid local PNGs; no network needed.\n')
    return root
