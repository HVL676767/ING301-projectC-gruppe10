import uvicorn
import json

from fastapi import FastAPI, Response
from fastapi.staticfiles import StaticFiles
from fastapi.responses import RedirectResponse, JSONResponse
from fastapi.encoders import jsonable_encoder

from tests.demo_house import DEMO_HOUSE

from smarthouse.domain import Actuator, Measurement
from smarthouse.dto import SmartHouseInfo, FloorInfo, RoomInfo, DeviceInfo, ActuatorStateInfo, ReadMeasurement

from pathlib import Path
import os
app = FastAPI()

smarthouse = DEMO_HOUSE

if not (Path.cwd() / "www").exists():
    os.chdir(Path.cwd().parent)
if (Path.cwd() / "www").exists():
    # http://localhost:8000/welcome/index.html
    app.mount("/static", StaticFiles(directory="www"), name="static")

# http://localhost:8000/ -> welcome page
@app.get("/")
def root():
    return RedirectResponse("/static/index.html")

# Health Check / Hello World
@app.get("/hello")
def hello(name: str = "world"):
    return {"hello": name}

#
# API endpoints for the smarthouse structural resources
#

@app.get("/smarthouse")
def get_smarthouse_info() -> SmartHouseInfo:
    """
    This endpoint returns an object that provides information
    about the general structure of the smarthouse.
    """
    return SmartHouseInfo.from_obj(smarthouse)


@app.get("/smarthouse/floor")
def get_floors() -> list[FloorInfo]:
    return [FloorInfo.from_obj(x) for x in smarthouse.get_floors()]

@app.get("/smarthouse/floor/{fid}")
def get_floor(fid: int) -> Response:
    for f in smarthouse.get_floors():
        if f.level == fid:
            return JSONResponse(content=jsonable_encoder(FloorInfo.from_obj(f)))
    return Response(status_code=404)

@app.get("/smarthouse/floor/{fid}/room")
def get_rooms(fid: int) -> list[RoomInfo]:
    for f in smarthouse.get_floors():
        if f.level == fid:
            return [RoomInfo.from_obj(r) for r in f.rooms]
    return Response(content = "Floor not found", status_code=404)


@app.get("/smarthouse/floor/{fid}/room/{rid}")
def get_room(fid: int, rid: int) -> Response:
    for f in smarthouse.get_floors():
        if f.level == fid:
            for r in f.rooms:
                if r.rid == rid:
                   return JSONResponse(content=jsonable_encoder(RoomInfo.from_obj(r)))
            return Response(content = "Room not found", status_code=404)
    return Response(content = "Floor not found", status_code=404)

@app.get("/smarthouse/device")
def get_devices() -> list[DeviceInfo]:
    return [DeviceInfo.from_obj(d) for d in smarthouse.get_devices()]

@app.get("/smarthouse/device/{uuid}")
def get_device(uuid: str) -> Response:

    if smarthouse.get_device_by_id(uuid):
        return(DeviceInfo.from_obj(smarthouse.get_device_by_id(uuid)))
    return Response(status_code=404)

#
# API endpoints for sensors resources
#

@app.get("/smarthouse/sensor/{uuid}/current")
def read_measurement(uuid: str) -> Response:
    sensor = smarthouse.get_device_by_id(uuid)
    if sensor.is_sensor():
        return(ReadMeasurement.from_obj(sensor))

    return Response(status_code=404)

@app.put("/smarthouse/sensor/{uuid}/current")
def update_sensor_measurement(uuid: str, measurement: Measurement) -> Response:
    t = measurement
    print(t)
    # print(json.loads(t))
    sensor = smarthouse.get_device_by_id(uuid)
    if sensor.is_sensor():
        sensor.set_current(measurement)
        return(ReadMeasurement.from_obj(sensor))

    return Response(status_code=404)

@app.delete("/smarthouse/sensor/{uuid}/current")
def delete_measurement(uuid: str) -> Response:

    sensor = smarthouse.get_device_by_id(uuid)
    if sensor.is_sensor():
        if sensor.get_current():
            sensor.set_current(None)
            return("Current deleted")
        else:
            return("No current is stored")

    return Response(status_code=404)

#
# API endpoints for actuator resources
#

@app.get("/smarthouse/actuator/{uuid}/state")
def read_actuator_state(uuid: str) -> Response:

    actuator = smarthouse.get_device_by_id(uuid)
    if actuator.is_actuator():
        return ActuatorStateInfo.from_obj(actuator)

    return Response(status_code=404)

@app.put("/smarthouse/actuator/{uuid}/state")
def update_sensor_state(uuid: str, target_state: ActuatorStateInfo) -> Response:

    actuator = smarthouse.get_device_by_id(uuid)
    if actuator.is_actuator():
        print(target_state.state)
        if target_state.state == 'on':
            actuator.turn_on()
        elif target_state.state == 'off':
            actuator.turn_off()
        else:
            return Response(status_code=404)
        return ActuatorStateInfo.from_obj(actuator)
        

    return Response(status_code=404)

if __name__ == '__main__':
    uvicorn.run(app, host="127.0.0.1", port=8000)