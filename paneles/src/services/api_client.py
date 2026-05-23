import requests

API_URL = "http://127.0.0.1:8000/api"


def send_analysis(name, image_path, paneles):
    data = {
        "name": name,
        "image": image_path,
        "panels": paneles
    }

    try:
        response = requests.post(f"{API_URL}/project", json=data)

        if response.status_code == 200:
            try:
                info = response.json()
            except Exception:
                info = {}

            saved = info.get("panels_saved")
            received = info.get("panels_received")
            errors = info.get("panel_errors")

            if saved is not None:
                print(
                    f"Enviado al backend: "
                    f"{saved}/{received} paneles guardados "
                    f"({errors} errores)"
                )
            else:
                print("Enviado al backend")
        else:
            print("Error:", response.text)

    except Exception as e:
        print("No se pudo conectar al backend:", e)


def get_projects():
    try:
        response = requests.get(f"{API_URL}/projects")

        if response.status_code == 200:
            return response.json()

        print("Error:", response.text)
        return []

    except Exception as e:
        print("Error conexion:", e)
        return []


def get_project_detail(project_id):
    try:
        response = requests.get(f"{API_URL}/project/{project_id}")

        if response.status_code == 200:
            return response.json()

        print("Error:", response.text)
        return None

    except Exception as e:
        print("Error conexion:", e)
        return None


def update_project(project_id, name):
    try:
        response = requests.put(
            f"{API_URL}/project/{project_id}",
            json={"name": name}
        )

        if response.status_code == 200:
            print("Nombre actualizado")
        else:
            print("Error:", response.text)

    except Exception as e:
        print("Error conexion:", e)


def delete_project(project_id):
    try:
        response = requests.delete(f"{API_URL}/project/{project_id}")

        if response.status_code == 200:
            print("Proyecto eliminado")
        else:
            print("Error:", response.text)

    except Exception as e:
        print("Error conexion:", e)


def update_panel_maintenance(project_name, panel_id,
                             maintenance_status, maintenance_history,
                             status=None, db_id=None):
    data = {
        "project_name": project_name,
        "panel_id": panel_id,
        "db_id": db_id,
        "status": status,
        "maintenance_status": maintenance_status,
        "maintenance_history": maintenance_history,
    }

    try:
        response = requests.post(
            f"{API_URL}/panel/maintenance",
            json=data,
            timeout=10,
        )

        if response.status_code == 200:
            return True, "Mantenimiento actualizado"

        return False, response.text

    except Exception as e:
        return False, f"Error conexion: {e}"


def _resolve_project_id_by_name(project_name: str, timeout: int = 10):
    try:
        response = requests.get(f"{API_URL}/projects", timeout=timeout)
    except requests.RequestException:
        return None

    if response.status_code != 200:
        return None

    try:
        projects = response.json()
    except ValueError:
        return None

    for p in projects:
        if p.get("name") == project_name:
            return p.get("id")

    return None


def download_project_report(project_identifier, save_path: str,
                            timeout: int = 60):
    if isinstance(project_identifier, str):
        project_id = _resolve_project_id_by_name(project_identifier)
        if project_id is None:
            return False, (
                f"No se encontro el proyecto '{project_identifier}' "
                "en el servidor."
            )
    else:
        project_id = project_identifier

    url = f"{API_URL}/project/{project_id}/report"

    try:
        response = requests.get(url, stream=True, timeout=timeout)
    except requests.RequestException as e:
        return False, f"No se pudo conectar con el servidor: {e}"

    if response.status_code == 404:
        return False, "El proyecto no existe o no tiene analisis registrados."

    if response.status_code != 200:
        return False, (
            f"El servidor respondio con codigo {response.status_code}. "
            f"Detalle: {response.text[:200]}"
        )

    try:
        with open(save_path, "wb") as f:
            for chunk in response.iter_content(chunk_size=8192):
                if chunk:
                    f.write(chunk)
    except OSError as e:
        return False, f"No se pudo escribir el archivo: {e}"

    return True, save_path
