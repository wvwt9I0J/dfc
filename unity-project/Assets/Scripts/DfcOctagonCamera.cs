using UnityEngine;

namespace DfcUnity
{
    /// <summary>
    /// 8 Köşeli MMA Oktagon Kafesi için Hafif Yukarıdan Başlayan 360° Serbest Oyuncu Kamerası
    /// </summary>
    public class DfcOctagonCamera : MonoBehaviour
    {
        public Transform target;
        public float distance = 5.6f;
        public float yaw = 0f;
        public float pitch = 28f; // Hafif yukarıdan MMA yayın açısı!
        public float sensitivity = 3.2f;

        private void LateUpdate()
        {
            if (target == null) return;

            if (Input.GetMouseButton(0))
            {
                yaw += Input.GetAxis("Mouse X") * sensitivity;
                pitch = Mathf.Clamp(pitch - Input.GetAxis("Mouse Y") * sensitivity, 8f, 75f);
            }
            float scroll = Input.GetAxis("Mouse ScrollWheel");
            distance = Mathf.Clamp(distance - scroll * 3.5f, 2.0f, 10.0f);

            // Hızlı açı tuşları (1: Üst-Çapraz, 2: Kuşbakışı, 3: Köşe, 4: Yakın)
            if (Input.GetKeyDown(KeyCode.Alpha1)) { yaw = 0f; pitch = 28f; distance = 5.6f; }
            if (Input.GetKeyDown(KeyCode.Alpha2)) { yaw = 0f; pitch = 68f; distance = 6.4f; }
            if (Input.GetKeyDown(KeyCode.Alpha3)) { yaw = -42f; pitch = 24f; distance = 4.6f; }
            if (Input.GetKeyDown(KeyCode.Alpha4)) { yaw = 12f; pitch = 14f; distance = 2.8f; }

            Quaternion rot = Quaternion.Euler(pitch, yaw, 0f);
            Vector3 offset = rot * new Vector3(0f, 0f, -distance);
            transform.position = target.position + Vector3.up * 1.0f + offset;
            transform.LookAt(target.position + Vector3.up * 1.0f);
        }
    }
}
