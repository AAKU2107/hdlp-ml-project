module noisy_adc_generator (
    input clk,
    output reg [11:0] noisy_data
);
    reg [3:0] index = 0;
    always @(posedge clk) begin
        case (index)
            4'd0:  noisy_data <= 12'd2148;
            4'd1:  noisy_data <= 12'd2418;
            4'd2:  noisy_data <= 12'd3258;
            4'd3:  noisy_data <= 12'd3378;
            4'd4:  noisy_data <= 12'd3848;
            4'd5:  noisy_data <= 12'd3278;
            4'd6:  noisy_data <= 12'd3308;
            4'd7:  noisy_data <= 12'd2518;
            4'd8:  noisy_data <= 12'd2098;
            4'd9:  noisy_data <= 12'd1228;
            4'd10: noisy_data <= 12'd1088;
            4'd11: noisy_data <= 12'd518;
            4'd12: noisy_data <= 12'd748;
            4'd13: noisy_data <= 12'd618;
            4'd14: noisy_data <= 12'd1138;
            4'd15: noisy_data <= 12'd1378;
            default: noisy_data <= 12'd2048;
        endcase
        index <= index + 1;
    end
endmodule

