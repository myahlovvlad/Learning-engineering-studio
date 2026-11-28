import json
import sys
import tempfile
import unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from install_skill import check_layout, node_supported, build_command

class InstallerTests(unittest.TestCase):
    def test_node_version(self):
        self.assertFalse(node_supported('v22.16.0'))
        self.assertTrue(node_supported('v22.20.0'))
        self.assertTrue(node_supported('v24.1.0'))
        self.assertFalse(node_supported('invalid'))
    def test_layout(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);(root/'SKILL.md').write_text('---\nname: learning-engineering-studio\ndescription: Test\n---\nRead references/test.md and scripts/tool.py.\n',encoding='utf-8')
            (root/'references').mkdir();(root/'scripts').mkdir()
            self.assertTrue(check_layout(root,required=()))
            (root/'references/test.md').write_text('test',encoding='utf-8');(root/'scripts/tool.py').write_text('pass',encoding='utf-8')
            self.assertEqual(check_layout(root,required=()),[])
    def test_command(self):
        args=build_command('npx','skills@1.5.22','owner/repo',['codex','claude-code'],global_scope=False,discover=False)
        self.assertEqual(args[:5],['npx','--yes','skills@1.5.22','add','owner/repo']);self.assertIn('--copy',args);self.assertNotIn('-g',args)
        self.assertIn('--list',build_command('npx','skills','owner/repo',[],False,True))
        self.assertIn('-g',build_command('npx','skills','owner/repo',['codex'],True,False))

if __name__=='__main__':unittest.main()
