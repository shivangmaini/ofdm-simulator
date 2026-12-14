# OFDM Transmitter–Receiver Simulation (Demonstration Application)
**A Minimal, Polished Digital Communications Laboratory Dashboard**  
*College Engineering Project Presentation • Electronics & Telecommunication Engineering*

---

## 1. Project Objective

This application provides an interactive, mathematically rigorous, single-dashboard simulation of an **Orthogonal Frequency Division Multiplexing (OFDM)** digital communication system.

The application focuses on the core transmitter-to-receiver workflow:
- **Random Binary Bit Generation** with seeded repeatability.
- **QPSK Modulation / Demodulation** with unit-energy Gray mapping.
- **Subcarrier Mapping** onto orthogonal frequency bins (with DC null).
- **IFFT** (frequency-to-time modulation) at the transmitter.
- **Cyclic Prefix** insertion (guard interval) and stripping.
- **AWGN Channel** with real-time adjustable SNR ($0\text{ dB}$ to $30\text{ dB}$).
- **FFT** (time-to-frequency recovery) at the receiver.
- **Channel Equalization & Slicing** with actual **Bit Error Rate (BER)** calculation.
- **Real-time Visualizations**: Constellation Diagram, Time-Domain Waveforms, Actual Simulated BER vs. SNR Waterfall Curve, and Subcarrier Spectrum.

---

## 2. Architecture & Components

```
┌────────────────────────────────────────────────────────────────────────┐
│                   React + TypeScript Dashboard (Port 5173)             │
│  - Single Main Dashboard (No complex navigation or multi-page bloat)   │
│  - Animated Block Diagram (Highlights Tx → Channel → Rx stages)        │
│  - I/Q Constellation Diagram (Ideal reference vs. received noisy cloud) │
│  - Time-Domain Waveform (Tx vs. Rx with highlighted Cyclic Prefix)     │
│  - Actual Simulated BER vs. SNR Curve (compared to analytical theory)  │
│  - Compact Results Panel (Transmitted bits, errors, BER, SNR)          │
└───────────────────────────────────┬────────────────────────────────────┘
                                    │ REST API (JSON)
                                    ▼
┌────────────────────────────────────────────────────────────────────────┐
│                     FastAPI + NumPy Engine (Port 8000)                 │
│  - Discrete Fourier Transforms: np.fft.ifft / np.fft.fft               │
│  - Gray Constellation Slicing & Euclidean Distance Matching            │
│  - Complex Additive Gaussian Thermal Noise Generation                  │
│  - Analytical Q-Function Benchmarking (SciPy erfc)                     │
└────────────────────────────────────────────────────────────────────────┘
```

---

## 3. How to Run the Application on macOS

### Prerequisites
- macOS terminal.
- Python 3.10+ (virtual environment included in `backend/.venv`).
- Node.js & npm (available via `/opt/homebrew/bin/node` or system PATH).

---

### Step 1: Start the Backend Server (Terminal 1)

```bash
cd <path-to-ofdm-simulator>/backend
source .venv/bin/activate
PYTHONPATH=. uvicorn api.main:app --host 0.0.0.0 --port 8000 --reload
```
*Backend API runs at: `http://localhost:8000` (Swagger docs: `http://localhost:8000/docs`).*

---

### Step 2: Start the Frontend Dashboard (Terminal 2)

```bash
cd <path-to-ofdm-simulator>/frontend
export PATH="/opt/homebrew/bin:$PATH"
npm run dev
```
*Frontend opens at: `http://localhost:5173`.*

---

## 4. Running the Automated Test Suite

To verify mathematical correctness (round-trip recovery, constellation normalization, noise power variance, and BER assertions):

```bash
cd <path-to-ofdm-simulator>/backend
source .venv/bin/activate
PYTHONPATH=. pytest tests/ -v
```
*Expected: 16 passing unit and integration tests in under 0.3 seconds.*

---

## 5. Live Demonstration Guide (For Presentation / Viva)

1. **Baseline / Ideal Validation**:
   - Set Channel to **Ideal (Noiseless)** and click **Run Simulation**.
   - Notice: **Bit Errors = 0**, **BER = 0.00e0**, and received constellation dots land exactly on the ideal points. This proves mathematical invertibility of the FFT/IFFT pipeline.
2. **Noise Impact (AWGN)**:
   - Switch Channel to **AWGN** and drag the SNR slider to **5 dB**.
   - Click **Run Simulation**. Notice how the received constellation dots disperse into noisy clouds and bit errors occur.
   - Now increase SNR to **20 dB**. The cloud tightly contracts around the ideal points, reducing BER to near zero.
3. **Animated Pipeline**:
   - Watch the pipeline stages illuminate from left to right (**Bit Gen → QPSK Mod → IFFT → +CP → Channel → -CP → FFT → Demod → BER Calc**), visually demonstrating the flow of data.
4. **BER vs. SNR Waterfall**:
   - Inspect the **BER vs. SNR Waterfall Curve** chart. Click **Update Curve** to trigger an actual multi-point Monte Carlo sweep across discrete SNR values and watch the simulated points track the analytical $P_b = Q(\sqrt{2 E_b / N_0})$ curve.
