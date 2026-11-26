import dht
import machine
import time
import network
from umqtt.simple import MQTTClient
sensor = dht.DHT22(machine.Pin(21))

# liitytään wi-fi-verkkoon
SSID = "Omahotspot"
PASSWORD = "Jonnes12"
wlan = network.WLAN(network.STA_IF)
wlan.active(True)
wlan.connect(SSID, PASSWORD)
print("Yhdistetään verkkoon…")
while not wlan.isconnected():
	time.sleep(1)
ip = wlan.ifconfig()[0]
print("IP-osoite:", ip)

# yhdistetään mqtt-brokeriin
client = MQTTClient(
b"picow",
b"iot.research.hamk.fi",
keepalive=60
)
client.connect()

# Alustetaan edelliset mittausarvot
edellinen_lampotila = None
edellinen_kosteus = None

try:
    while True:
        try:
            # Luetaan anturin arvot
            sensor.measure()
            lampotila = sensor.temperature()
            kosteus = sensor.humidity()

            print(lampotila, "°C", kosteus, "%")

            # Lähetetään lämpötila, jos arvo on muuttunut
            if lampotila != edellinen_lampotila:
                client.publish(
                    b"HAMK/Fo/DHT22/2606338/lampotila",
                    b"lampotila muuttui"
                )
                edellinen_lampotila = lampotila

                print("Lämpötila: MQTT-viesti lähetetty.")
            else:
                print("Lämpötila: Ei lähetetty, arvo ennallaan.")

            # Lähetetään kosteus, jos arvo on muuttunut
            if kosteus != edellinen_kosteus:
                client.publish(
                    b"HAMK/Fo/DHT22/2606338/kosteus",
                    b"kosteus muuttui"
                )
                edellinen_kosteus = kosteus

                print("Kosteus: MQTT-viesti lähetetty.")
            else:
                print("Kosteus: Ei lähetetty, arvo ennallaan.")

        except (RuntimeError, OSError) as virhe:
            print("Mittaus- tai yhteysvirhe:", virhe)

        # Odotetaan 10 sekuntia
        time.sleep(10)

# lopetetaan ohjelma
except KeyboardInterrupt:
    print("\nOhjelma lopetetaan.")