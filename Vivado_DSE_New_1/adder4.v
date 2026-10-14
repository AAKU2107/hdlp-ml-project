module adder4 (
    input clk,
    input [7:0] A,
    input [7:0] B,
    input [7:0] C,
    input [7:0] D,
    output reg [9:0] Y
);
    // Pipeline Stage 1 registers
    reg [8:0] sum_ab;
    reg [8:0] sum_cd;

    always @(posedge clk) begin
        // Stage 1
        sum_ab <= {1'b0, A} + {1'b0, B};
        sum_cd <= {1'b0, C} + {1'b0, D};

        // Stage 2
        Y <= {1'b0, sum_ab} + {1'b0, sum_cd};
    end
endmodule
