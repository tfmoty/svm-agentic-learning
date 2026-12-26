import unittest
import json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
class ArtifactTests(unittest.TestCase):
    def test_single_source_notebook_and_script(self):
        self.assertTrue((ROOT/'scripts/build_materials.py').exists(),'material builder required')
        import subprocess,sys
        subprocess.run([sys.executable,'scripts/build_materials.py'],cwd=ROOT,check=True)
        import nbformat
        nb=nbformat.read(ROOT/'SVM_practice.ipynb',as_version=4);nbformat.validate(nb)
        cells=[c for c in nb.cells if c.cell_type=='code']
        self.assertEqual(len(cells),8)
        for n,c in enumerate(cells,1):self.assertEqual(c.source,(ROOT/f'cells/cell{n}.py').read_text())
        from svm_lab.content import SLIDES,CELL_NOTES,CELL_GUIDES,PREDICTIONS,RESULT_TEMPLATES
        script=(ROOT/'lesson_script.md').read_text()
        markdown='\n'.join(c.source for c in nb.cells if c.cell_type=='markdown')
        for n,guide in CELL_GUIDES.items():
            self.assertIn(guide['theory'], script)
            for line in guide['code']:
                self.assertIn(line,script)
                self.assertIn(line,markdown)
            self.assertIn(RESULT_TEMPLATES[n],script)
        for q in PREDICTIONS.values():
            for key in ('prompt','hint','explanation'):
                self.assertIn(q[key],script)
            self.assertIn(q['prompt'],markdown)
        for slide in SLIDES:
            self.assertIn(slide['text'],script)
            if 'question' in slide:self.assertIn(slide['question']['prompt'],script)
        self.assertTrue(all(c.execution_count is None and not c.outputs for c in cells))
        self.assertEqual(json.loads((ROOT/'student_design.json').read_text()),dict(kernel=None,C=None,gamma=None,reason=None))
if __name__=='__main__':unittest.main()
