"""Print-size type shared by the manuscript's vector illustrations."""
from matplotlib import font_manager, rcParams


def set_paper_type():
    for name in ('Times New Roman', 'Nimbus Roman', 'Liberation Serif'):
        try:
            font_manager.findfont(font_manager.FontProperties(family=name), fallback_to_default=False)
        except ValueError:
            continue
        rcParams.update({'font.family': name, 'font.size': 11, 'mathtext.fontset': 'cm',
                         'pdf.fonttype': 42, 'pdf.use14corefonts': False, 'axes.unicode_minus': True})
        return
    raise RuntimeError('Install a Times-compatible serif font before rebuilding the illustration.')
