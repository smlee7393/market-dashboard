"""자료마다 다른 모양을 제대로 읽는지 (가짜 자료로 점검)"""
import sys, os, json, io, zipfile
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'tools')); import build_bible as G
assert sum(G.CH) == 1189 and len(G.CH) == 66 == len(G.USFM) == len(G.EN) == len(set(G.USFM))
a = G.p_getbible(json.dumps({'books': [{'nr': 40, 'chapters': [{'chapter': 1, 'verses': [{'chapter': 1, 'verse': 1, 'text': ' 아브라함과  다윗의 자손 \n'}]}]}]}).encode()); assert a[39][0][0] == '아브라함과 다윗의 자손'
b = G.p_bolls(json.dumps([{'book': 40, 'chapter': 1, 'verse': 2, 'text': 'In the<S>1722</S> beginning<br/>was <i>it</i>'}]).encode()); assert b[39][0] == ['', 'In the beginning was it'], b[39][0]
c = G.p_helloao(json.dumps({'books': [{'id': 'PSA', 'chapters': [{'chapter': {'number': 23, 'content': [{'type': 'heading', 'content': ['x']}, {'type': 'hebrew_subtitle', 'content': ['A Psalm of David.']}, {'type': 'verse', 'number': 1, 'content': [{'text': 'The LORD is my shepherd;', 'poem': 1}, {'noteId': 3}, {'text': 'I shall not want.', 'poem': 2}, {'lineBreak': True}]}]}}]}]}).encode()); assert c[18][22] == ['The LORD is my shepherd; I shall not want.'], c[18][22]
d = G.p_bsbtxt('Verse\tBerean Standard Bible\nGenesis 1:1\tIn the beginning God created the heavens and the earth.\nPsalm 23:1\tThe LORD is my shepherd; I shall not want.\n1 John 4:7\tBeloved, let us love one another,\nSong of Solomon 1:1\tThis is Solomon’s Song of Songs.\n'.encode()); assert d[0][0][0].startswith('In the') and d[18][22][0].startswith('The LORD') and d[61][3][6].startswith('Beloved') and d[21][0][0]
buf = io.BytesIO(); z = zipfile.ZipFile(buf, 'w'); z.writestr('spaRV1909_vpl.txt', '\ufeffGEN 1:1 EN el principio crió Dios los cielos y la tierra.\nJOH 3:16 Porque de tal manera amó Dios al mundo\nEZE 1:1 Y fué\n1JO 4:7 Carísimos\nTOB 1:1 no\n'); z.close()
e = G.p_vpl(buf.getvalue()); assert e[0][0][0].startswith('EN el') and e[42][2][15].startswith('Porque') and e[25][0][0] == 'Y fué' and e[61][3][6] == 'Carísimos'
print('자료 읽기 점검 통과')
