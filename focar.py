# lisätään picon tarvitsemat moduulit
from machine import Pin, PWM
from time import sleep

# Luo led olio
led = Pin("LED", Pin.OUT)

# Moottori A
e1 = PWM(Pin(28))
m1 = Pin(27, Pin.OUT)

# Moottori B
e2 = PWM(Pin(26))
m2 = Pin(22, Pin.OUT)

# funktio ledin vilkuttamiselle
def vilkuta():
    led.on()
    sleep(2)
    led.off()


# liikkumus funktiot
def eteenpäin():
    m1.value(1) # oikean moottorin suunta
    m2.value(1) # vasemman moottorin suunta
    e1.duty_u16(30000) # oikean moottorin nopeus
    e2.duty_u16(30000) # vasemman moottorin nopeus
    sleep(1) # ajoaika

def käännyoikealle():
    m1.value(0)
    m2.value(1)
    e1.duty_u16(30000)
    e2.duty_u16(30000)
    sleep(1)

def käännyvasemmalle():
    m1.value(1)
    m2.value(0)
    e1.duty_u16(40000)
    e2.duty_u16(40000)
    sleep(1)

def taaksepäin():
    m1.value(0)
    m2.value(0)
    e1.duty_u16(30000)
    e2.duty_u16(30000)
    sleep(1)

def pysähdy():
    m1.value(0)
    m2.value(0)
    e1.duty_u16(0)
    e2.duty_u16(0)
    sleep(1)

# Aseta PWM-taajuus 1000 Hz
e1.freq(1000)
e2.freq(1000)

