import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1]
class MailTests(unittest.TestCase):
    def test_export_is_local_and_send_requires_exact_consent(self):
        self.assertTrue((ROOT/'svm_lab/mail.py').exists(), 'consent-based exporter required')
        from svm_lab.core import Lesson
        from svm_lab.mail import export_record,send_record,consent_phrase
        with tempfile.TemporaryDirectory() as d:
            lesson=Lesson(Path(d)/'session',mode='test')
            result=export_record(lesson,Path(d)/'export','학번','테스트','nobody@example.invalid')
            self.assertTrue(Path(result['eml']).exists())
            self.assertIn('학번',Path(result['record']).read_text())
            with patch('smtplib.SMTP_SSL') as smtp:
                for phrase in ('', '동의', consent_phrase(result)):
                    with self.assertRaises(ValueError): send_record(lesson,result,phrase)
                smtp.assert_not_called()
            self.assertNotIn('email_accepted',[e['type'] for e in lesson.events()])
    def test_stale_pre_final_export_cannot_be_sent(self):
        from svm_lab.core import Lesson
        from svm_lab.mail import export_record,send_record,consent_phrase
        with tempfile.TemporaryDirectory() as d:
            lesson=Lesson(Path(d)/'session',mode='student')
            manifest=export_record(lesson,Path(d)/'export','20260001','TEST FIXTURE','nobody@example.invalid')
            lesson.state['final']={'fixture':'unit test only; not an actual student completion'}
            with patch.dict('os.environ',{'SVM_SMTP_HOST':'example.invalid','SVM_SMTP_USER':'test@example.invalid','SVM_SMTP_PASSWORD':'TEST-NOT-A-CREDENTIAL'}), patch('smtplib.SMTP_SSL') as smtp:
                with self.assertRaises(ValueError):send_record(lesson,manifest,consent_phrase(manifest))
                smtp.assert_not_called()

    def test_header_injection_rejected(self):
        self.assertTrue((ROOT/'svm_lab/mail.py').exists())
        from svm_lab.core import Lesson
        from svm_lab.mail import export_record
        with tempfile.TemporaryDirectory() as d:
            lesson=Lesson(Path(d),mode='test')
            with self.assertRaises(ValueError):export_record(lesson,Path(d)/'export','123','Kim','x@example.com\nBcc: a@example.com')
if __name__=='__main__':unittest.main()
