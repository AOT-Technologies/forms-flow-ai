package org.bpm.utils.dto;

import com.fasterxml.jackson.annotation.JsonIgnoreProperties;
import lombok.Data;

@Data
@JsonIgnoreProperties(ignoreUnknown = true)
public class VariableValueDto {
    /** The type. */
    private String type;
    /** The value. */
    private Object value;
}
