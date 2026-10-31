// =============================================================================
// Testbench: Hardware Validation Simulation for Noisy ADC + FIR LPF
// Design Name : tb_hardware_validation
// Target Unit : top_hardware_validation.v
// =============================================================================

`timescale 1ns / 1ps

module tb_hardware_validation;

    // Testbench Signals
    reg clk;

    // Instantiate Top-Level Validation Wrapper
    top_hardware_validation uut (
        .clk(clk)
    );

    // -------------------------------------------------------------------------
    // 50 MHz Clock Generator (Period = 20 ns, 10 ns High / 10 ns Low)
    // -------------------------------------------------------------------------
    initial begin
        clk = 1'b0;
        forever #10 clk = ~clk;
    end

    // -------------------------------------------------------------------------
    // Simulation Control & Waveform Monitor
    // -------------------------------------------------------------------------
    initial begin
        $display("================================================================");
        $display(" [SIM START] Testing 12-Bit Noisy ADC Input -> FIR LPF Pipeline");
        $display("================================================================");

        // Optional VCD wave dump for GTKWave / Vivado simulator
        $dumpfile("tb_hardware_validation.vcd");
        $dumpvars(0, tb_hardware_validation);

        // Wait for power-on reset sequence (por_shift counts to 64 clock cycles)
        wait(uut.rst_n == 1'b1);
        $display("[%0t ns] Reset released. System initialized.", $time);

        // Run simulation across multiple DSP sample cycles
        // Sample prescaler = 500 clock cycles (10 us per DSP sample at 100 kSPS)
        // 50 samples = 500 us = 500,000 ns
        #500000;

        $display("================================================================");
        $display("[%0t ns] Simulation finished successfully.", $time);
        $display("================================================================");
        $finish;
    end

    // Monitor DSP sample events
    always @(posedge clk) begin
        if (uut.sample_strobe) begin
            $display("[%0t ns] ADC Input: %d (12-bit) | Filtered Output: %d (16-bit signed)",
                     $time, uut.noisy_data, uut.filter_out);
        end
    end

endmodule

