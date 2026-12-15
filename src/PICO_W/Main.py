import uasyncio as asyncio
from microdot import Microdot
from machine import Pin
import network
import Secrets as Secrets
import Temp
import Gas
from Wifi import wait_for_connection
import Constant

LOGGER_ON=True

def connect_wifi(timeout_seconds=30):
    wlan = network.WLAN(network.STA_IF)
    wlan.active(True)
    wlan.connect(Secrets.SSID, Secrets.WIFI_PASSWORD)
    wait_for_connection(wlan, timeout_seconds)
    if(LOGGER_ON):
        print("Connected to WiFi: ",  wlan.ifconfig()[0])
    return wlan.ifconfig()[0]

app = Microdot()
led = Pin('LED', Pin.OUT)
ip = connect_wifi()
temp = Temp.Temp(16)
mq135 = Gas.Gas(27, logger_on=LOGGER_ON)

async def heartbeat():
    while True:
        led.value(1) 
        await asyncio.sleep(0.25)
        led.value(0)
        await asyncio.sleep(5)
        
@app.route('/temp')
async def get_data(request):
    if(LOGGER_ON):
        print(f"sensor data requested from {request.headers.get('User-Agent')} at {request.headers.get('request-start-time')}")
    temp_f = temp.get_temp_f()
    hum = temp.get_humidity()
    if(LOGGER_ON):
        print(f"Temp: {temp_f} Humidity : {hum}")
    return {'Temp': round(temp_f, 1) , 'Humidity':hum }, 200

@app.route('/data')
async def get_data(request):
    if(LOGGER_ON):
        print(f"sensor data requested from {request.headers.get('User-Agent')} at {request.headers.get('request-start-time')}")
    temp_f = temp.get_temp_f()
    hum = temp.get_humidity()
    co2_ppm = mq135.read_sensor(gas=Constant.CO2)
    alcohol_ppm = mq135.read_sensor(gas=Constant.ALCOHOL)
    ammonia_ppm = mq135.read_sensor(gas=Constant.AMMONIA)
    smoke_ppm = mq135.read_sensor(gas=Constant.Smoke)
    co_ppm = mq135.read_sensor(gas=Constant.CO)
    if(LOGGER_ON):
        print(
            f"Temp: {temp_f} Humidity : {hum} co2_ppm: {co2_ppm} "
            f"alcohol_ppm: {alcohol_ppm} ammonia_ppm: {ammonia_ppm} "
            f"smoke_ppm: {smoke_ppm} co_ppm: {co_ppm}"
        )
    return {
        'Temp': round(temp_f, 1),
        'Humidity': hum,
        'co2_ppm': round(co2_ppm, 2),
        'alcohol_ppm': round(alcohol_ppm, 2),
        'ammonia_ppm': round(ammonia_ppm, 2),
        'smoke_ppm': round(smoke_ppm, 2),
        'co_ppm': round(co_ppm, 2),
    }, 200

@app.route('/gas')
async def get_gas(request):
    if(LOGGER_ON):
        print(f"sensor data requested from {request.headers.get('User-Agent')} at {request.headers.get('request-start-time')}")
    co2_ppm = mq135.read_sensor(gas=Constant.CO2)
    alcohol_ppm = mq135.read_sensor(gas=Constant.ALCOHOL)
    ammonia_ppm = mq135.read_sensor(gas=Constant.AMMONIA)
    smoke_ppm = mq135.read_sensor(gas=Constant.Smoke)
    co_ppm = mq135.read_sensor(gas=Constant.CO)
    if(LOGGER_ON):
        print(
            f"co2_ppm: {co2_ppm} alcohol_ppm: {alcohol_ppm} "
            f"ammonia_ppm: {ammonia_ppm} smoke_ppm: {smoke_ppm} co_ppm: {co_ppm}"
        )
    return {
        'co2_ppm': round(co2_ppm, 2),
        'alcohol_ppm': round(alcohol_ppm, 2),
        'ammonia_ppm': round(ammonia_ppm, 2),
        'smoke_ppm': round(smoke_ppm, 2),
        'co_ppm': round(co_ppm, 2),
    }, 200

@app.route('/warm')
async def get_warm_status(request):
    if(LOGGER_ON):
        print(f"sensor data requested from {request.headers.get('User-Agent')} at {request.headers.get('request-start-time')}")
    warmed = mq135.is_warm()
    if(LOGGER_ON):
        print(f"warmed: {warmed}")
    return {'warmed': warmed }, 200

async def main():
    if(LOGGER_ON):
        print("starting...")
    await asyncio.gather(
        app.start_server(port=80),
        heartbeat()
    )

try:
    asyncio.run(main())
except Exception as e:
    if(LOGGER_ON):
        print(f"Error: {e}")