"""Customer text, word for word (order and spelling exactly as supplied). second column = how the speaker actually says it, only for alignment."""
import os
TEXT='''Ассалому алейкум бародаро апаҳо
Коротко и ясно ҳамада мефаҳмонм
авиакассаи худмона кушодагем, Avia Muhojir Кадомеда ки чӣ намуди билет даркор бошад — аз Тоҷикистон ба Россия, ё ки аз Россия ба Тоҷикистон, ё ки аз Тоҷикистон ба тамоми давлатҳо билет даркор бошад — ба ҳамин номерода @PHONE@ муроҷиат кнен ба нархи арзон билет ёфта дода метавонем ва кадоме ки агар ки билет даркор набошад просто ҳами номерора дар контактон сохранить карда монен мабодо яке ягон шиносатонда билет даркор мешава ё ин ки ягон руз шумода билет даркор мешавад ҳатман муроҷиат кнен — билетора ба нархи арзон ёфта дода метонем
Номеро дар рӯи экран ва дар комментария мондагийм
Ҳатман муроҷиат кунед'''
SAY='''assalom aleykum barodar apo korotko i yasno hamada mefahmonam aviakassai khudmona kushodagem avia muhojir kadomeda ki chi namudi bilet darkor boshad az tojikiston ba rossiya yo ki az rossiya ba tojikiston yo ki az tojikiston ba tamomi davlatora bileton darkor boshad mana hamin nomeroda murojiat knen ba narkhi arzon bilet yofta dodaton metonem va kadomeda ki agar ki bilet darkor naboshad prosto hami nomerora dar kontakton sokhranit karda monen mabodo yake yagon shinosonda bilet darkor meshavad yo ki_ ki yagon ruz shumoda bilet darkor meshavad hatman murojiat knen biletora ba narkhi arzon yofta doda metonem nomero dar rui ekran va dar kommentariya mondagem hatman murojiat kuned'''.split()
PHONE=os.environ.get('AVIA_PHONE','+7 000 000-00-00')
def tokens():
    t=TEXT.replace(PHONE,'@PHONE@').split(); return [x for x in t if x not in('—',)]
WORDS=[w for w in tokens() if w!='@PHONE@']
if __name__=='__main__': print(len(WORDS),len(SAY)); [print(a,b) for a,b in zip(WORDS,SAY)]
