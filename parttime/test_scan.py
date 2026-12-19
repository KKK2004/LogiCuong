"""Local checks. No network or real secrets."""
import os,unittest,json
from unittest.mock import patch
from xml.etree import ElementTree as ET
import scan

class Tests(unittest.TestCase):
    def check(self,text):
        return scan.evaluate(text,'','','','https://www.facebook.com/groups/1/posts/2','Facebook','',None,True)
    def test_district(self):
        row=self.check('Tuyen nhan vien kho part-time Go Vap')
        self.assertEqual(row['location'],'Gò Vấp, TP. Hồ Chí Minh')
        self.assertNotIn('noDegree',row)
    def test_time(self):
        self.assertEqual(self.check('Tuyển nhân viên kho full time xoay ca'),'schedule')
    def test_industry(self):
        self.assertEqual(self.check('Tuyển phục vụ part time'),'industry')
    def test_degree(self):
        self.assertEqual(self.check('Tuyển kho part time tốt nghiệp THPT'),'requirements')
    def test_experience(self):
        self.assertEqual(self.check('Tuyển kho part time 1 năm kinh nghiệm'),'requirements')
    def test_risk(self):
        self.assertEqual(self.check('Tuyển kho part time đặt cọc'),'invalid')
    def test_region(self):
        self.assertEqual(scan.evaluate('Warehouse','', 'Singapore','Part-time','https://example.com','demo','demo',None),'region')
    def test_link(self):
        self.assertFalse(scan.link('https://www.facebook.com/groups/1'))
        self.assertTrue(scan.link('https://www.google.com/url?q=https%3A%2F%2Fm.facebook.com%2Fgroups%2F1%2Fposts%2F2'))
    def test_feed(self):
        with patch.dict(os.environ,{'PARTTIME_ALERTS_FEEDS':'{"t":"https://www.google.com/alerts/feeds/11/22"}','GOOGLE_ALERTS_FEEDS':''}):
            db={}
            entry='<entry><title>Tuyển soạn hàng part time 0900000000</title><link href="https://www.facebook.com/groups/1/posts/2"/></entry>'
            scan.facebook(db,lambda _:ET.fromstring('<feed xmlns="http://www.w3.org/2005/Atom">'+entry*2+'</feed>'))
            self.assertEqual(len(db['facebook']),1)
            self.assertNotIn('0900000000',json.dumps(db))
            self.assertNotIn('alerts/feeds',json.dumps(db))
            scan.facebook(db,lambda _:ET.fromstring('<feed/>'))
            self.assertEqual(db['fbStatus']['received'],0)
            scan.facebook(db,lambda _:1/0)
            self.assertEqual(db['fbStatus']['errors'],1)
            self.assertEqual(len(db['facebook']),1)
if __name__=='__main__':unittest.main()
